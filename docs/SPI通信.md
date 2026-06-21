# USB转SPI模块

基于jtool USB转SPI模块实现的Python适配层，封装设备扫描、打开、基础SPI读写等常用操作，简化上层调用。

jtool函数封装在`jtoollib.py`内，

**JSPI设备管理函数**

| 函数                                             | 功能                                            |
| ------------------------------------------------ | ----------------------------------------------- |
| `scan_devices_sn()`                              | 扫描设备并返回设备 SN 列表。                    |
| `scan_devices_raw()`                             | 返回 DLL 原始扫描信息，适合调试设备类型及编号。 |
| `open_device(..., dev_type=DevTypeEnum.dev_spi)` | 通用设备打开接口，也可以指定打开 SPI 设备。     |
| `close_device(handle)`                           | 关闭设备句柄。                                  |

所有设备管理函数和JI2C模块共用。

```python
import jtoollib

h = jtoollib.open_spi_device(idx=0)
try:
    pass
finally:
    jtoollib.close_device(h)
```

**SPI参数配置**

| 函数                          | 功能                       |
| ----------------------------- | -------------------------- |
| `jspi_set_vcc(handle, val)`   | 设置 SPI 设备的 VCC 档位。 |
| `jspi_set_vio(handle, val)`   | 设置 SPI IO 电压档位。     |
| `jspi_set_speed(handle, val)` | 设置 SPI 时钟速度档位。    |
| `jspi_reboot(handle)`         | 重启 JSPI 设备。           |

电压和速率的配置只做python声明，dll中未给出可输入的值，这些函数不必配置，模块实际配置由其固件确定

**SPI操作**

| 函数                                                         | 功能                                                         |
| ------------------------------------------------------------ | ------------------------------------------------------------ |
| `spi_write_only(handle, data, ck=..., firstbit=...)`         | 主机只发送数据，不读取返回内容。整个 `data` 在一次 CS 事务中发出。 |
| `data = spi_read_only(handle, length, ck=..., firstbit=...)` | 主机只产生时钟，不发送信息，仅接收信息；适用于ADC等只需下拉CS并产生CK即可发送消息的器件 |
| `rx = spi_write_read(handle, data, ck=..., firstbit=...)`    | 全双工读写，发送多少就接收多少，注意在主机命令发送完成前接收的数据无意义需丢弃，适用常规SPI事物 |

```python
jtoollib.spi_write_only(h, [0x06])       # 发送 WREN
jtoollib.spi_write_only(h, b"\x9F")

rx = jtoollib.spi_write_read(
    h,
    [0x9F, 0x00, 0x00, 0x00]
)

jedec_id = rx[-3:]
```

**带CMD的SPI事务**

```python
spi_write_with_cmd(
    handle,
    cmd=None,
    data=None,
    addr=None,
    alt=None,
    dummy_len=FIELDLEN_TYPE.FIELD_NONE,
    cmd_len=None,
    addr_len=None,
    alt_len=None,
    qspi_type=QSPI_TYPE.SINGLEALL,
    ck=SPICK_TYPE.LOW_1EDG,
    firstbit=SPIFIRSTBIT_TYPE.ENDIAN_MSB,
)
```

用于实现以下帧格式的SPI事务：

```python
CMD + ADDR + ALT + DUMMY + DATA
```

- `cmd` 默认按1字节发送。

- `addr` 默认按3字节发送。地址位宽不能自适应，需要显式指定`addr_len`
  - `addr_len=FIELDLEN_TYPE.FIELD_ONE    # 8位`
  - `addr_len=FIELDLEN_TYPE.FIELD_TWO    # 16位`
  - `addr_len=FIELDLEN_TYPE.FIELD_THREE  # 24位`
  - `addr_len=FIELDLEN_TYPE.FIELD_FOUR   # 32位`

- `alt` 默认按1字节发送。

- 普通 SPI 使用 MSB first、Mode 0。

- `SINGLEALL` 模式会将所有字段组合后通过 `spi_write_only()` 一次发出。

示例

```python
# 读取 JEDEC ID
jedec = jtoollib.spi_read_with_cmd(
    h,
    cmd=0x9F,
    length=3
)

# 从 Flash 地址 0x001000 读取 16 字节
data = jtoollib.spi_read_with_cmd(
    h,
    cmd=0x03,
    addr=0x001000,
    length=16
)

# Fast Read，需要一个 Dummy Byte
data = jtoollib.spi_read_with_cmd(
    h,
    cmd=0x0B,
    addr=0x001000,
    dummy_len=jtoollib.FIELDLEN_TYPE.FIELD_ONE,
    length=16
)
```

**QSPI操作**

已实现，文档TODO



 # FLASH操作

在LCD模组中，SPI主要用于存储TCON或Touch IC的FW的FLASH通信，

FLASH烧录FW相关操作较多，其相关函数单独封装在`flash.py`内，

```python
import flash
import jtoollib

h = jtoollib.open_device(
    idx=0,
    dev_type=jtoollib.DevTypeEnum.dev_spi
)

try:
    nor = flash.Flash(h, flash.FlashModel.GD25Q40C)
    nor.program_file("firmware.bin", verify=True)
finally:
    jtoollib.close_device(h)
```

创建flash对象时，需显式指定FLASH型号，创建时校验FLASH JEDEC ID，不符报错；

FLASH具体烧录操作见示例文件


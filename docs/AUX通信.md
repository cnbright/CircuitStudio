# 显卡适配

OperateCardLin实例对于不同的显卡需以不同参数初始化，在`card)lib.init(CardID)`内控制，针对不同显卡对应ID分别为intel_edp:0   intel_dp:1   amd_edp:2   nvidia:3  Qualcomm:5  amd_dp:6

一次初始化流程如下，

```python
import OperateCardLib

if __name__ == "__main__":
    try:
        # Assuming the DLL is named 'OperateCardLib.dll' and located in the same directory
        dll_path = "./OperateCardLib.dll"
        card_lib = OperateCardLib.ANX_ANX2176(dll_path)

        # Initialize the card
        # CardID是以下值;intel_edp:0   intel_dp:1   amd_edp:2   nvidia:3  Qualcomm:5  amd_dp:6
        card_lib.init(6)

        read_data = card_lib.read_dpcd(0x0000, 16)
        print("Read DPCD Data:", read_data.hex(" ").upper())

        display(card_lib.parse_dpcd(read_data))

        # Clean up
        card_lib.free_lib()
    finally:
        del card_lib
        

```

```cmd
Read DPCD Data: 14 14 C4 41 00 10 01 C0 02 00 00 00 1F 0B 80 00

{'DPCD v.': '1.4', 'Max Link Rate': '5.4Gbps/lane', 'Max Lane Count': '4-lane'}
```

对于AMD显卡，程序可直接运行；

对于NVINDA显卡，管理员权限运行Vsocde后，ipynb和py均可运行；

对于INTEL显卡，管理员权限运行Vsocde后，py可运行；jupyter内核以管理权限运行后，ipynb可运行；



连接要通讯的屏幕时，尽量保证显卡仅通过DP和一块屏幕连接。对于一块显卡通过DP连接到多个显示器的情况，需要关闭其他显示器；



# AUX通信

封装了AUX基础通讯包括：

- DPCD通信
  - DPCD写：`write_dpcd(self, addr: int, data: bytes)`
  - DPCD读：`read_dpcd(self, addr: int, length: int)`

- IIC OVER AUX通信
  - IIC OVER AUX写：`iic_write(self, addr: int, offset: int, data: bytes)`
  - IIC OVER AUX单字节写：`iic_write_s(self, addr: int, data: int)`
  - IIC OVER AUX读：`iic_read(self, addr: int, offset: int, length: int)`
  - IIC OVER AUX单字节读：`iic_read_s(self, addr: int) -> int`

> 对于IIC引出产品，IIC OVER AUX功能均可由IIC替代，原生IIC通讯流程更简单、速率更高

另提供了一个DPCD解析函数，输入 DPCD 的前 16 字节并返回详细含义，以区分屏幕之用：

- `parse_dpcd(self, read_data: bytes)`



针对不同TCON，各自有不同的AUX Code，彼此不兼容，针对下列TCON提供了不同实例：

- ANX系列：`ANX_ANX2176`

- NOVA系列：`Nova_NT71877`
- Parade系列：`Parade_TC3410`

各TCON示例分别提供下列方法：

> 以NOVA为例，各TCON略有不同

- `iic_over_aux_write(self, slave_addr, reg_addr, reg_val: list)`
- `iic_over_aux_read(self, slave_addr, reg_addr, len)`
- `write_vcom(self, reg_val)`
- `read_vcom(self)`
- `change_gamma(self, gamma_reg, reg_val)`
- `write_tcon_reg(self, page, reg_addr, reg_val)`
- `read_tcon_reg(self, page, reg_addr)`



# AUX说明

AUX采用名义比特率1Mbps的曼彻斯特Ⅱ编码在一条差分对上传输，

为半双工通讯，一问一答模式，即所有完整通讯均包括:

- request 事务
- replay 事务



所有传输，均以DPTX方的preamble"SYNC"开始，以DPRX方的"STOP"结束，SYNC后衔接COMM3:0，接着传输20-bit地址，ADDR19:0.

> DP还使用这20bit进行和IIC设备通讯。

除IIC-OVER-AUX传输外，在command和addres后，还需要传输data bytes。

> BURST data传输最多16字节。



对于AUX一般语法如下：

| Byte |          | Byte 2             | Byte 3    | Byte 4  | Byte N | Last Byte |
| ---- | -------- | ------------------ | --------- | ------- | ------ | --------- |
| SYNC | SYNC END | COMM3:0\|ADDR19:16 | ADDR15:18 | ADDR7:0 | Data   | STOP      |

包含command，address，data三部分。

- SYNC，同步头：由16-32个连续逻辑0曼彻斯特-II编码构成；
- SYNC END，同步结束：两个时钟周期高+两个时钟周期低；
- STOP，通讯结束：两个时钟周期高+两个时钟周期低；

![image-20250828132601777](AUX通信.assets/image-20250828132601777.png)

![image-20250828132704426](AUX通信.assets/image-20250828132704426.png)

![image-20250828133329497](AUX通信.assets/image-20250828133329497.png)

也是由于每次request和replay事务均需要进行长时间的SYNC操作，导致在相同时钟速率下AUX的通讯效率远低于IIC；



## Command（3：0）

command的长度为4bit，由4位曼彻斯特-II码组成

![image-20250810223645394](AUX通信.assets/image-20250810223645394.png)

总体分为下列两类事务：

- Request Command
- Replay Command



### Request Command

对于 request command，

> section 2.115  2.11.7 
>
> or
>
> section 2.8.1.2起

request CMD共有下列6种有效组合：

| cmd    | note                 |
| ------ | -------------------- |
| 1000➡8 | DPCD（Native AUX）写 |
| 1001➡9 | DPCD（Native AUX）读 |
| 0100➡4 | IIC写启动通讯        |
| 0000➡0 | IIC写通讯中          |
| 0101➡5 | IIC读启动通讯        |
| 0001➡1 | IIC读通讯中          |



#### Native DPCD CMD

DPCD WRITE（8）：向0x004F0写入长度为4的数据0x04 0x00 0x00 0x08

![image-20250828110259612](AUX通信.assets/image-20250828110259612.png)



DPCD READ（9）：向0x004F4读取长度为1的数据，回复得到0x09

![image-20250828110107879](AUX通信.assets/image-20250828110107879.png)





#### IIC OVER AUX CMD

| Bit 3                                                 | Bit 2 | Bit 1 | Bit 0 |                  |
| ----------------------------------------------------- | ----- | ----- | ----- | ---------------- |
| 0                                                     | 0/1   | 0     | 0     | IIC-over-AUX，写 |
|                                                       | 0/1   | 0     | 1     | IIC-over-AUX，读 |
|                                                       |       | 1     | 1     | 保留             |
| 1                                                     | 0     | 0     | 0     | Native AUX，写   |
|                                                       | 0     | 0     | 1     | Native AUX，读   |
| 0，为IIC-over-Aux事务请求<br/>1，为Nativa AUX事务请求 |       |       |       |                  |

对于IIC事务，其格式为：

写，START►【1001000\|0】►ACK

查询最后一个IIC写状态



一个IIC WRITE，向device addr 0x4F，写入值0x81

![image-20250828133700095](AUX通信.assets/image-20250828133700095.png)

一个IIC READ，向device addr 0x4f读取

![image-20250828134253195](AUX通信.assets/image-20250828134253195.png)




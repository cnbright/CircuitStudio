# NOVA

![image-20251110160743006](合成code.assets/image-20251110160743006.png)

用ImHEX打开TCON BIN后，

Gamma寄存器对应下列地址：

![image-20251110160318942](合成code.assets/image-20251110160318942.png)





0x34D0对应0xB4D0，其余Gamma依次对应

> TCON Page最高位置1 

双击对应地址修改后，保存后得到的新Bin极为修改过的code。



EDID对应下列地址：

![image-20251110160545654](合成code.assets/image-20251110160545654.png)

上图位置对应EDID BLCOK1



# ANX

对于ANX 71876，
0x1836~0x184b为对应Gamma寄存器，

![image-20251110161128173](合成code.assets/image-20251110161128173.png)

> 对应osbid 0x0a, offset 0x0069~0x7E
>
> ANX 71877对应地址在1876-188b附近，或18B0附近



EDID对应下列地址：

![image-20251110161302331](合成code.assets/image-20251110161302331.png)

上图位置对应EDID BLCOK1





# Parade

直接将cfg.bin上传到该网站即可修改Gamma并修复CRC：

[BIN CRC 校验与修复工具](http://view.brightboy.top/view/display\parade_crc.html)

以下为原理说明，

Gamma寄存器位于![image-20251110153230634](合成code.assets/image-20251110153230634.png)下列位置

<img src="合成code.assets/image-20251110153029914.png" alt="image-20251110153029914" style="zoom:50%;" />

分别对应下列灰阶：

L255+ ，L254+,  L247+,  l223+,  L191+, L127+, L63+, L31+, L7+, L1+, L0+, L0-, L1- ....

如FF前的两个字节04 63，对应了`WriteReg(0x04,0x62,0xFF)`中的Page 0x04和Reg 0x62



EDID位于![image-20251110160005201](合成code.assets/image-20251110160005201.png)下列位置：

![image-20251110160041305](合成code.assets/image-20251110160041305.png)

## Parade CRC

Parade Bin具有两处CRC校验，修改内容后如不修改CRC，Panel上电无显

从文件起始读取（LE）：

1. `header_len = u16le(data[0x00..0x01])`
2. `payload_len = u16le(data[0x04..0x05])`
3. `payload_crc_stored = u16le(data[0x06..0x07])`
4. `header_crc_offset = header_len - 2`
   - `header_crc_stored = u16le(data[header_crc_offset .. header_crc_offset+1])`

如对于14WU联想，其header_len = 0x0020，

在前32字节为文件header，header的最后两字节为payload_crc，

### 2. 确定 CRC 覆盖范围

#### 2.1 payload 覆盖范围（用于 payload_crc）

标准范围：

- `payload_start = header_len`
- `payload_end = header_len + payload_len`  （开区间右边界）

必须满足：

- `0 <= payload_start <= payload_end <= file_size`

如果 `payload_len` 不合理导致越界/为0，则采用兜底（你工具里也支持）：

- `payload_end = file_size`
- 可选：把 `payload_len` 修正为 `file_size - header_len` 并写回 `0x04..0x05`

#### 2.2 header 覆盖范围（用于 header_crc）

- `header_crc` 覆盖：`data[0 : header_len - 2]`
- `header_crc` 存储：`data[header_len - 2 : header_len]`

------

### 3. 必须更新的校验项（两处 CRC）

这类 bin **至少有两处 CRC**，都必须正确：

#### A) payload_crc（位置固定）

- **存储位置**：`0x06..0x07`
- **计算数据**：`data[payload_start : payload_end]`

#### B) header9_crc（位置随 header_len 变化）

- **存储位置**：`(header_len-2)..(header_len-1)`（例如 0x1E..0x1F）
- **计算数据**：`data[0 : header_len-2]`

------

### 4. 关键：更新顺序（不能颠倒）

因为 `payload_crc` 字段（0x06..0x07）位于 header 内，并且 **header_crc 的覆盖范围包含 0x06..0x07**，所以：

1. **先更新 payload_crc**
   - `payload_crc = CRC16(data[payload_start : payload_end])`
   - 写回 `data[0x06..0x07] = payload_crc (LE)`
2. **再更新 header_crc**
   - `header_crc = CRC16(data[0 : header_len-2])`
   - 写回 `data[header_len-2 : header_len] = header_crc (LE)`

> 只做第 1 步会导致 header_crc 失效，从而“文件仍不能用”。










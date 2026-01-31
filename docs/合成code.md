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

Gamma寄存器位于![image-20251110153230634](合成code.assets/image-20251110153230634.png)下列位置

<img src="合成code.assets/image-20251110153029914.png" alt="image-20251110153029914" style="zoom:50%;" />

分别对应下列灰阶：

L255+ ，L254+,  L247+,  l223+,  L191+, L127+, L63+, L31+, L7+, L1+, L0+, L0-, L1- ....

如FF前的两个字节04 63，对应了`WriteReg(0x04,0x62,0xFF)`中的Page 0x04和Reg 0x62



EDID位于![image-20251110160005201](合成code.assets/image-20251110160005201.png)下列位置：

![image-20251110160041305](合成code.assets/image-20251110160041305.png)

修改完Bin后通过下述工具修复CRC后即可使用

[BIN CRC 校验与修复工具](http://view.brightboy.top/view/display\parade_crc.html)



# Himax

对于83132-B，其Gamma在Bin中的位置如下：

![image-20260131201642999](合成code.assets/image-20260131201642999.png)

修改bin后通过下述工具修复CRC即可

[HIMAX CRC修复](http://view.brightboy.top/view/display\Himax_CRC.html)

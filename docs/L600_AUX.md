# L600

L600的FPGA提供了以下AUX相关函数：

```C
// DPCD写
int FPGA_WriteDpTxAux(u8 Chn, u32 DpcdAddr, u8 *SendBufPtr, u16 ByteCount,
int *AuxReplyPtr);
// DPCD读
int FPGA_ReadDpTxAux(u8 Chn, u32 DpcdAddr, u8 *RecvBufPtr, u16 ByteCount,
int *AuxReplyPtr);
// IIC Over AUX 写
int FPGA_WriteDpTxAuxIic(u8 Chn, u8 IicAddr, u8 *SendBufPtr, u16 ByteCount, u8 Mot);
// IIC Over AUX读
int FPGA_ReadDpTxAuxIic(u8 Chn, u8 IicAddr, u8 *RecvBufPtr, u16 ByteCount, u8 Mot);
```





**DPCD写示例**

edp3 AUX通道操作，向DPCD 0X102写入值长度为1的值0xC0

```c
unsigned char wrVal[10];

int AuxReply;
int Status;

wrVal[0] = 0xC0;
Status=FPGA_WriteDpTxAux(DpTx_AuxChnMarkToAuxChn(E_AUX_Port_3), 0x00102, wrVal, 1, &AuxReply);

//下列为错误抛出，可略去
if (Status) {
	debugt(1, "ERROR: AUX write failed %d\r\n", Status);
}
if (AuxReply != AUX_ACK_REPLIED) {
   debugt(1, "WARNING: %s\r\n", TEST_AuxStatusToString(AuxReply));
}
```



**DPCD读示例**

edp3 AUX通道操作，向DPCD 0x4c1读取长度为1的值

```C
rdVal[0] =0x00;

Status=FPGA_ReadDpTxAux(DpTx_AuxChnMarkToAuxChn(E_AUX_Port_3), 0x004c1, rdVal,1,&AuxReply);
if (Status) {
	debugt(1, "ERROR: AUX write failed %d\r\n", Status);
}

if (AuxReply != AUX_ACK_REPLIED) {
	debugt(1, "WARNING: %s\r\n", TEST_AuxStatusToString(AuxReply));
}

printf("\r\n rdVal[0] = 0x%02x\r\n ",rdVal[0]);
```



**IIC Over AUX 写**

edp3 AUX通道操作，IIC Over AUX向Slave 0x60写入长度为3的数据`[0x02, 0x04, 0x00]`

```C
//IIC地址采用7bit
tmp[0] =0x02;
tmp[1] =0x04;
tmp[3] =0x00; 
Status=FPGA_WriteDpTxAuxIic(DpTx_AuxChnMarkToAuxChn(E_AUX_Port_3), 0x00060,tmp, 3, 0);//I2C Write MOT (4)

if (Status) {
	debugt(1, "ERROR: AUX write failed %d\r\n", Status);
}
```



edp3 AUX通道操作，IIC Over AUX向Slave 0x4F写入长度为1的数据`[0x56]`

```
tmp[0] =0x56;
Status=FPGA_WriteDpTxAuxIic(DpTx_AuxChnMarkToAuxChn(E_AUX_Port_3), 0x0004F,tmp, 1, 0);//I2C Write MOT (4)
if (Status) {
	debugt(1, "ERROR: AUX write failed %d\r\n", Status);
}
```





**IIC Over Aux 读**

TODO
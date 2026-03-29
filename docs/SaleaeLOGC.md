# 硬件准备

使用前通过调节两旋钮位置，使得图中两处的共模电压保持在1.2V附近：

![image-20260329171726293](SaleaeLOGC.assets/image-20260329171726293.png)

供电可以通过外部12V火牛头，或排针处的3.3V；

单端信号输出用于其他型号LA，Saleae LA可直接插在排母处；

<img src="SaleaeLOGC.assets/image-20260329171812707.png" alt="image-20260329171812707" style="zoom:50%;" />



# 软件准备

**下载**

Saleae LA上位软件LOGIC 2：[Downloads | Saleae](https://www.saleae.com/downloads)

AUX LLA插件：[cnbright/DPAUXAnalyzerV2LLA: Saleae Logic 2 DisplayPort AUX low-level analyzer V2 (FrameV2 port).](https://github.com/cnbright/DPAUXAnalyzerV2LLA)

AUX HLA插件：[cnbright/DPAUXAnalyzerHLA: Saleae Logic 2 DisplayPort AUX transaction-level high-level analyzer.](https://github.com/cnbright/DPAUXAnalyzerHLA)

**配置**

LLA下载Release版本dll后放到Logic2 Custom LLA文件夹，文件夹路径见deit->setting->Custom Low Leavel Analyzers；

HLA仓库下载后，在Logic2内，Extensions->Load Existing Extension->选择对应JSON安装；



# 测试

1. 在Chanel 0添加AUX LLA，配置默认；
2. 在AUX LLA上添加AUX HLA，配置默认；
3. 解析结果一般可只保留Summary;

![image-20260329172855331](SaleaeLOGC.assets/image-20260329172855331.png)
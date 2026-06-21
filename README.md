# circuit_project

#### 介绍
用于NB项目电路调试

#### 仓库架构
- docs：项目说明文档
- lib：python库文件
- exp：示例程序



**注意⚠**

电脑点灯前，关闭夜间模式、设置仅目标屏幕或扩展，目标屏幕DPI 100%，点对点分辨率

# Docs

- [SPI通信](docs/SPI通信.md)：USB转SPI模块及FLASH烧录的说明文档

- [IIC通信](docs/IIC通信.md)：USB转IIC模块的说明文档
- [AUX通信](docs/AUX通信.md)：AUX通信库的说明文档
- [色彩分析仪](docs/色彩分析仪.md)：色彩分析仪库的说明文档
- [绘图](docs/绘图.md)：绘图库的说明文档
- [Porch](https://docs.qq.com/slide/DUmV0Q3RLc3FHSHZa)：基于CRU实现windows系统输出任意Porch DP信号
- [专用治具](docs/专用治具.md)：各类IC专用治具的SOP
- [pywinauto](docs/pywinauto.md)：基于pywinauto实现windows GUI自动化的说明
- [合成code](docs/合成code.md)：基于ImHex对code bin文件修改
- [L600 AUX通讯](docs/L600_AUX.md)：L600 AUX通信流程的说明
- [AUX协议分析](docs/SaleaeLOGC.md)：基于Saleae Logic实现的AUX LLA&HLA解析AUX事务



# Lib

依赖安装

```shell
pip install pyserial numpy pandas matplotlib opencv-python notebook pywinauto -i https://pypi.tuna.tsinghua.edu.cn/simple some-package

```



IIC通信库：

```cmd
jtool.dll
jtoollib.py
```

AUX通信库：

```cmd
OperateCardLib.dll
OperateCardLib.py
```

色彩分析仪库：

```
OpticalSensor.py
```

绘图库：

```cmd
pic_window.py
```



# Exp

- AUX功能：基于各TCON AUX实现的各类功能示例
- VCOM烧录：基于IIC的通用VCOM烧录程序，和基于各TCON AUX的专用VCOM烧录程序
- VOP测试：针对各PMIC的IIC及AUX VOP测试程序
- Gamma相关：Gamma自动调试&Gamma测试
- GUI自动化：针对未提供接口的测试需求，基于pywinauto实现GUI自动化
- H7 Tool：使用H7 TOOL编程实现脱机烧录、调试PMIC等功能
- FLASH烧录：FLASH烧录&校验相关的示例


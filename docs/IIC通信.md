# USB转IIC模块

基于jtool USB转I2C模块实现的Python适配层，封装设备扫描、打开、基础 I²C 读写等常用操作，简化上层调用。



程序调用前，将IIC模块的GND SDA SCL对应连接到edp转板的相应引脚，并将对应保护PIN拉高（一般连接到edp转板的GPIO5），对于带有保护PIN的产品，使用IIC OVER AUX时同样需要拉高；

![image-20251109195212198](IIC通信.assets/image-20251109195212198.png)



## IIC通信

进行IIC通信前需选中I2C模块句柄：

```python
import jtoollib as jt

devices = jt.scan_devices_sn()
handle = jt.open_device(devices[0])
```

通信结束后，需释放I2C模块句柄，避免其他程序无法重新访问模块

```
jt.jtool.DevClose(handle)
```



封装了以下通信函数：

- `i2c_write_no_reg(handle, addr, data)`：单字节写
- `i2c_write(handle, addr, reg, data)`：多字节写
- `i2c_read(handle, addr, reg, length=1)`：读


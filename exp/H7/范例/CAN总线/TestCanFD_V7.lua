--F01=蜂鸣4声,Func01()

--打开CAN控制器 : 经典CAN, FIFO数据长度8，1.4M波特率
can_bus("open", 2, 2, 500000, 1000000)
beep()

function Func01()
	can_bus("send", 0x111, 0, 0, "\x01\x04")
	print("send 0x111, 0104")
end
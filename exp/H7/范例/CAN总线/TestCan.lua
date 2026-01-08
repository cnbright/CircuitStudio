--F01=发送10,SendCan(10)
--F02=发送1000,SendCanQuit(1000)
--F03=发送10000,SendCanQuit(10000)

--打开CAN控制器 : 经典CAN, FIFO数据长度8，1.4M波特率
can_bus("open", 0, 8, 500000, 500000)
beep()

--循环发送，控制V6开发板LED
function SendCan(count)
	local bin = ""
	print("发送", count)
	beep()
	for i=0,count - 1,1 do		
		bin = string.char(i % 4)
		can_bus("send", 0x321, 0, 0, bin) --id, 标准帧, 数据帧, 二进制数据
		delayms(200)
	end
	beep()
	print("发送完毕")
end

--循环发送，控制V6开发板LED
function SendCanQuit(count)
	local bin = ""
	print("发送", count)
	beep()
	for i=0,count - 1,1 do		
		bin = string.char(i % 4)
		can_bus("send", 0x321, 0, 0, "12345678") --id, 标准帧, 数据帧, 二进制数据
		delayus(200)
	end
	beep()
	print("发送完毕")
end
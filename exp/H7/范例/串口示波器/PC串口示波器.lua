--F01=TTL输出,StartOutput1()
--F02=RS232输出,StartOutput2()

function StartOutput1(void)
	local i
	local tx_str
	local ch = {}
	
	beep()
	
	print("请打开串口示波器观察结果")
	
	print("输出1000个点,50ms间隔 总时长50秒")
	
	for i = 0, 1000, 1 do
		ch[1] = 2  * math.sin(((i + 0) / 256) * 2 * 3.14159)
		ch[2] = 4  * math.cos(((i + 32) / 256) * 2 * 3.14159)
		ch[3] = i % 20
		ch[4] = 6  * math.sin(((i + 64) / 256) * 2 * 3.14159)
		ch[5] = 8  * math.sin(((i + 128) / 256) * 2 * 3.14159)
		ch[6] = 10 * math.sin(((i + 96) / 256) * 2 * 3.14159)
		
		tx_str = string.format("%f,%f,%f,%f,%f,%f\r\n", 
			ch[1],ch[2],ch[3],ch[4],ch[5],ch[6])
		print_wave(tx_str)
		delayms(50)
	end
	
	print("输出完毕")
	beep()
end

function StartOutput2(void)
	local i
	local tx_str
	local ch = {}
	
	beep()

	print("请打开串口示波器观察结果")

	print("输出1000个点,50ms间隔")
	
	for i = 0, 1000, 1 do
		ch[1] = 2  * math.sin(((i + 0) / 256) * 2 * 3.14159)
		ch[2] = 4  * math.cos(((i + 32) / 256) * 2 * 3.14159)
		ch[3] = i % 20
		ch[4] = 6  * math.sin(((i + 64) / 256) * 2 * 3.14159)
		ch[5] = 8  * math.sin(((i + 128) / 256) * 2 * 3.14159)
		ch[6] = 10 * math.sin(((i + 96) / 256) * 2 * 3.14159)
		
		tx_str = string.format("%f,%f,%f,%f,%f,%f\r\n", 
			ch[1],ch[2],ch[3],ch[4],ch[5],ch[6])
		print_wave(tx_str)
		delayms(50)
	end
	
	print("输出完毕")
	beep()
end
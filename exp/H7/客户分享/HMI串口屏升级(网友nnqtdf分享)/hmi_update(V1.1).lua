--F01=低速下载,hmi_update(115200)
--F02=高速下载,hmi_update(256000)
--F03=超速下载,hmi_update(921600)

print("陶晶池串口屏固件升级程序\n")
function hmi_update(update_Baud)
	local Baud_rate={9600,115200}
	local COM = 1
	local rx_str
	local rx_len
	local flag
	local com_str
	local file_len
	local bao
	local end_bao_len
	local connect_flag
	local bytes
	local bin
	
	print("强制下载波特率:"..update_Baud)	
	for i=1,2,1 do
		print("尝试联机--波特率:"..Baud_rate[i])
		uart_cfg(COM, Baud_rate[i], 0, 8, 1)	
		uart_send(COM, "\xff\xff\xff")
		uart_send(COM, "connect\xff\xff\xff")--联机指令
		rx_len, rx_str = uart_recive(COM, 100, 1000)

		if(rx_len>50)then
			flag=string.find(rx_str,"comok")--在返回的数据中查找comok字符串
			if(flag==nil)then
				beep()
				print("联机失败")
				delayms(500)
			else
				beep()
				connect_flag=0x5AA5
				break
			end
		else
			beep()
			print("联机失败")
			delayms(500)
		end
	end	
	
	if(connect_flag~=0x5AA5)then--联机失败，退出小程序
		return
	end	
	
	file_len=f_size("0:/H7-TOOL/Lua/HMI升级/hmi.tft")--得到HMI固件文件大小
	com_str= string.format("固件大小：%d",file_len)
	print(com_str)
	com_str= string.format("whmi-wri %d,%d,0\xff\xff\xff",file_len,update_Baud)--发送文件大小和下载时使用的波特率
	uart_send(COM, com_str)
	delayms(30)
	uart_cfg(COM, update_Baud, 0, 8, 1)--波特率设置为下载波特率
	rx_len, rx_str = uart_recive(COM, 1, 5000)	
	if(rx_str~="\x05")then--判断HMI返回数据是不是单字节05，语法是否正确？？？
		print("等待HMI返回数据超时")
		beep()
		delayms(500)
		beep()		
		return
	end	
	
	bao=file_len/4096--总的发送帧数
	end_bao_len=file_len%4096--最后一帧数据长度
	if(end_bao_len>0)then
		bao=bao+1
	else
		end_bao_len=4096
	end	
	
	print("开始下载...")
	for i=1,bao,1 do
		if(i<bao-1)then
			bytes, bin = f_read("0:/H7-TOOL/Lua/HMI升级/hmi.tft", i*4096-4096, 4096)
			uart_send(COM, bin)
			rx_len, rx_str = uart_recive(COM, 1, 1000)
			if(rx_str~="\x05")then
				print("等待HMI返回数据超时")
				beep()
				delayms(500)
				beep()
				return
			end
		else
			bytes, bin = f_read("0:/H7-TOOL/Lua/HMI升级/hmi.tft", i*4096-4096, end_bao_len)
			uart_send(COM, bin)
		end		
		--com_str="进度："..tostring(math.ceil(i/bao*100)).."%"
		com_str="总帧数:"..tostring(math.floor(bao)).." 当前帧:"..tostring(i)
		print(com_str)
	end
	
	print("HMI固件升级完成")
	beep()
	
end


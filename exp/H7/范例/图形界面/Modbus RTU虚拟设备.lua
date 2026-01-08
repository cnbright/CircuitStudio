--GUIMODE=1   --用于识别GUI程序还是print程序

--该文件未开发完成，暂时不可用。2021-11-09

COMx = 7

--本机地址
Addr485 = 1

--DO输出寄存器定义
REG01_ADDR = {0,1,2,3,4,5,6,7}
REG01_DATA = {0,1,0,1,0,1,0,0}
REG01_NUM = #REG01_ADDR

--DI输入寄存器定义
REG02_ADDR = {0,1,2,3,4,5,6,7}
REG02_DATA = {1,0,0,0,0,0,0,1}
REG02_NUM = #REG02_ADDR

--保持寄存器定义
REG03_ADDR = {0,1,2,3,4,5,6,7}
REG03_DATA = {0,0,0,0,0,0,0,0}
REG03_NUM = #REG03_ADDR

--RTU 应答代码
RSP_OK			= 0			--成功
RSP_ERR_CMD = 0x01	--不支持的功能码
RSP_ERR_REG_ADDR	= 0x02	--寄存器地址错误
RSP_ERR_VALUE		= 0x03	--数据值域错误
RSP_ERR_WRITE		= 0x04	--写入失败

--解码用二进制数组
g_bin = {}
g_RxCount = 0

g_TxBuf = {}
g_TxCount = 0

g_RspCode = RSP_OK
		
function main(void)
	local rx_str
	local rx_len
	
	beep()
	
	lcd_clr(0xFFFF) --背景白色
	
	DispTitle("Modbus IO虚拟设备")
	
	lcd_refresh()
	
	--gpio 设置为uart
	gpio_cfg(0, 5)
	gpio_cfg(1, 5)
	
	--uart_cfg(port, BaudRate, Parity, WordLength, StopBits)
	uart_cfg(COMx, 115200, 0, 8, 1)
	
	while(1)
	do		
		DispResult() --显示读取结果		
		lcd_refresh()
		
		rx_len, rx_str = uart_recive(COMx, 200, 100, 5)
		if (rx_len > 0) then
			beep()
			AnalyzeRTU(rx_str)
		end
	end
end

function AnalyzeRTU(data)
	local i
	
	g_RxCount = #data
	
	--转换到整数数组存放
	for i = 1,g_RxCount,1 do
		g_bin[i] = tonumber(string.byte(data, i,i))
	end
	
	--判断首字节地址
	if (g_bin[1] ~= Addr485) then
		return
	end	
	
	if (g_bin[2] == 1) then MODS_01H()		
	elseif (g_bin[2] == 2) then MODS_02H()	
	elseif (g_bin[2] == 3) then MODS_03H()	
	elseif (g_bin[2] == 4) then MODS_04H()	
	elseif (g_bin[2] == 5) then MODS_05H()	
	elseif (g_bin[2] == 6) then MODS_06H()	
	elseif (g_bin[2] == 0x0F) then MODS_0FH()	
	elseif (g_bin[2] == 0x10) then MODS_10H()	
	else
	end	
	
	--应答发送数据
	if (g_TxCount > 1) then
		local s = ""
		
		for i = 1, g_TxCount, 1 do
			s = s..string.char(g_TxBuf[i] & 0xFF)
		end
		uart_send(COMx, s)
		g_TxCount = 0
	end
	
end

-- 01H
function MODS_GetDOState(reg)
	local i
	local value = 0
	local err = 1	--0是OK
	
	for i = 1, REG01_NUM, 1 do
		if (REG01_ADDR[i] == reg) then
			value = REG01_DATA[i]
			err = 0
			break
		end
	end

	return err, value
end

--05h 0fh
function MODS_WriteDO(reg, state)
	local i
	local err = 1	--0是OK
	
	for i = 1, REG01_NUM, 1 do
		if (REG01_ADDR[i] == reg) then
			REG01_DATA[i] = state
			err = 0
			break
		end
	end

	return err, value
end

-- 02H
function MODS_GetDIState(reg)
	local i
	local value = 0
	local err = 1	--0是OK
	
	for i = 1, REG02_NUM, 1 do
		if (REG02_ADDR[i] == reg) then
			value = REG02_DATA[i]
			err = 0
			break
		end
	end

	return err, value
end

function ReadRegValue_03H(reg)
	local value = 0
	local err = 1	--0是OK
	
	return err, value
end

function WriteRegValue_06H(reg, value)
	local err = 1	--0是OK
	
	return er
end

function ReadRegValue_04H(reg)
	local value = 0
	local err = 1	--0是OK
	
	return err, value
end

--读DO
function MODS_01H()
	local reg
	local num
	local status = {}
	local m
	local i
	
	reg = g_bin[3] * 256 + g_bin[4]
	num = g_bin[5] * 256 + g_bin[6]
	
	if (num > REG01_NUM) then
		g_RspCode = RSP_ERR_REG_ADDR
		goto err_ret
	end	

	m = math.floor((num + 7) / 8)
	for i = 1, m, 1 do
		status[i] = 0
	end	
	
	for i = 0, num - 1, 1 do 
		local value
		local re
		local idx

		re, value = MODS_GetDOState(i + reg)
		if (re == 0) then
			if (value == 1) then
				idx = 1 + math.floor(i / 8)
				status[idx] = status[idx] | (1 << (i % 8))
			end
		else
			g_RspCode = RSP_ERR_REG_ADDR
			break
		end
	end
	
	print (g_RspCode)
::err_ret::
  if (g_bin[1] ~= 0x00) then --00广播地址不应答, FF地址应答
		if (g_RspCode == RSP_OK) then --正确应答
			g_TxCount = 1
			g_TxBuf[g_TxCount] = Addr485  
			g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = 0x01
			g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = m --返回字节数
			
			for i = 1, m,1 do
				g_TxCount = g_TxCount + 1
				g_TxBuf[g_TxCount] = status[i] 
			end
			MODS_SendWithCRC()
		else
			MODS_SendAckErr(g_RspCode) --告诉主机命令错误
		end
  end
end

--读DI
function MODS_02H()
	local reg 
	local num 
	local i 
	local m 
	local status = {}

	g_RspCode = RSP_OK 

	if (g_RxCount ~= 8) then
		g_RspCode = RSP_ERR_VALUE  --数据值域错误
		goto err_ret 
	end

	reg = g_bin[3] * 256 + g_bin[4]   --寄存器号
	num = g_bin[5] * 256 + g_bin[6]   --寄存器个数

	m = math.floor((num + 7) / 8)
	
	if (m > 0) then
		for i = 1, m, 1 do
			status[i] = 0
		end
		for i = 0, num - 1, 1 do
			local value
			local re
			local idx

			re, value = MODS_GetDIState(reg + i)
			if (re == 0) then
				if (value == 1) then
					idx = 1 + math.floor(i / 8)
					status[idx] = status[idx]  | (1 << (i % 8))
				end
			else
				g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
				break 
			end
		end
	else
		g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
	end

::err_ret::
	if (g_bin[1] ~= 0x00) then --00广播地址不应答, FF地址应答Addr485
		if (g_RspCode == RSP_OK) then --正确应答
			g_TxCount = 1 
			g_TxBuf[g_TxCount] = Addr485
			g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = 0x02  
			g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = m

			for i = 1, m, 1 do
				g_TxCount = g_TxCount + 1
				g_TxBuf[g_TxCount] = status[i]			
			end
			MODS_SendWithCRC()
		else
			MODS_SendAckErr(g_RspCode)  --告诉主机命令错误
		end
	end
end

--读保持寄存器
function MODS_03H()
	local regaddr 
	local num 
	local value 
	local i 

	g_RspCode = RSP_OK 

	if (g_RxCount ~= 8) then
		g_RspCode = RSP_ERR_VALUE  --数据值域错误
		goto err_ret 
	end

	regaddr = g_bin[3] * 256 + g_bin[4] 
	num = g_bin[5] * 256 + g_bin[6] 
	if (num == 0 or num > 256) then
		g_RspCode = RSP_ERR_VALUE  --数据值域错误
		goto err_ret 
	end

::err_ret::
	if (g_bin[1] ~= 0x00) then --00广播地址不应答, FF地址应答Addr485
		if (g_RspCode == RSP_OK) then --正确应答
			local re
			local value
		
			g_TxCount = 1 
			g_TxBuf[g_TxCount] = Addr485
			g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = 0x03
			g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = num * 2
			
			for i = 1,num,1 do
				re = ReadRegValue_03H(regaddr) regaddr = regaddr + 1
				if (re == 0) then
					g_TxCount = g_TxCount + 1
					g_TxBuf[g_TxCount] = value >> 8
					g_TxCount = g_TxCount + 1
					g_TxBuf[g_TxCount] = value
				else
					g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
					goto err_ret 
				end
			end
			MODS_SendWithCRC()
		else
			MODS_SendAckErr(g_RspCode)  --告诉主机命令错误
		end
	end
end

--读模拟量寄存器
function MODS_04H()
	local regaddr 
	local num 
	local value 
	local i 

	g_RspCode = RSP_OK 

	if (g_RxCount ~= 8) then
		g_RspCode = RSP_ERR_VALUE  --数据值域错误
		goto err_ret 
	end

	regaddr = g_bin[3] * 256 + g_bin[4] 
	num = g_bin[5] * 256 + g_bin[6]
	
	if (num == 0 or num > 256) then
		g_RspCode = RSP_ERR_VALUE  --数据值域错误
		goto err_ret 
	end

::err_ret::
	if (g_bin[1] ~= 0x00) then --00广播地址不应答, FF地址应答Addr485
		if (g_RspCode == RSP_OK) then --正确应答
			local re
			local value
			
			g_TxCount = 1 
			g_TxBuf[g_TxCount] = Addr485		
			g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = 0x04 			
			g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = num * 2

			for i = 1, num, 1 do
				re, value = ReadRegValue_04H(regaddr)
				regaddr = regaddr + 1
				if (re == 0) then
					g_TxCount = g_TxCount + 1
					g_TxBuf[g_TxCount] = value >> 8
					g_TxCount = g_TxCount + 1
					g_TxBuf[g_TxCount] = value 				
				else
					g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
					goto err_ret 
				end
			end
			MODS_SendWithCRC()
		else
			MODS_SendAckErr(g_RspCode)  --告诉主机命令错误
		end
	end
end

--写单个DO寄存器
function MODS_05H()
	local reg 
	local value 

	g_RspCode = RSP_OK 

	if (g_RxCount ~= 8) then
		g_RspCode = RSP_ERR_VALUE  --数据值域错误
		goto err_ret 
	end

	reg = g_bin[3] * 256 + g_bin[4]   	--寄存器号
	value = g_bin[5] * 256 + g_bin[6]   --数据

	if (value == 0xff00) then
		if (MODS_WriteDO(reg, 1) ~= 0) then
			g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
		end
	elseif (value == 0x0000) then
		if (MODS_WriteDO(reg, 0) ~= 0) then
			g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
		end
	else
		g_RspCode = RSP_ERR_VALUE  --寄存器值域错误
	end

::err_ret::
	if (g_bin[1] ~= 0x00) then --00广播地址不应答, FF地址应答Addr485
		if (g_RspCode == RSP_OK) then --正确应答
			MODS_SendAckOk()
		else
			MODS_SendAckErr(g_RspCode)  --告诉主机命令错误
		end
	end
end

--写单个保持寄存器
function MODS_06H()
	local reg 
	local value 

	g_RspCode = RSP_OK 

	if (g_RxCount ~= 8) then
		g_RspCode = RSP_ERR_VALUE  --数据值域错误
		goto err_ret 
	end

	reg = g_bin[3] * 256 + g_bin[4]          --寄存器号
	value = g_bin[5] * 256 + g_bin[6]   --寄存器值

	if (WriteRegValue_06H(reg, value) ~= 0) then
		g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
	end
	
::err_ret::	
	if (g_bin[1] ~= 0x00) then --00广播地址不应答, FF地址应答Addr485
		if (g_RspCode == RSP_OK) then --正确应答
			MODS_SendAckOk()
		else
			MODS_SendAckErr(g_RspCode)  --告诉主机命令错误
		end
	end
end

--写多个DO寄存器
function MODS_0FH()
	local regaddr 
	local num 
	local m 
	local i 
	local status = {}

	g_RspCode = RSP_OK 

	if (g_RxCount < 10) then
		goto err_ret 
	end

	regaddr = g_bin[3] * 256 + g_bin[4] 
	num = g_bin[5] * 256 + g_bin[6] 
	m = g_bin[7]
	if ((m + 9) ~= g_RxCount) then
		g_RspCode = RSP_ERR_VALUE 
		goto err_ret 
	end
	
	if (math.floor((num + 7) / 8) ~= m) then
		g_RspCode = RSP_ERR_VALUE  --寄存器地址错误
		goto err_ret 
	end
	
	if (m > 0) then
		for i = 1, m, 1 do
			status[i] = g_bin[7 + i]
		end
		for i = 0, num - 1, 1 do
			print(i, status[1 + math.floor(i / 8)], (1 << (i % 8)) )
			if ((status[1 + math.floor(i / 8)] & (1 << (i % 8))) ~= 0) then
				if (MODS_WriteDO(regaddr, 1) ~= 0) then
					g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
					break 
				end
			else
				if (MODS_WriteDO(regaddr, 0) ~= 0) then					
					g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
					break 
				end
			end
			regaddr = regaddr + 1
		end
	else
			g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
	end
		
::err_ret::
	if (g_bin[1] ~= 0x00) then --00广播地址不应答, FF地址应答Addr485
		if (g_RspCode == RSP_OK) then --正确应答
			g_TxCount = 1
			g_TxBuf[g_TxCount] = Addr485    g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = 0x0F  		  g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = g_bin[3]   g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = g_bin[4]   g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = g_bin[5]   g_TxCount = g_TxCount + 1
			g_TxBuf[g_TxCount] = g_bin[6]  

			MODS_SendWithCRC()
		else
			MODS_SendAckErr(g_RspCode)  --告诉主机命令错误
		end
	end
end

--写多个保持寄存器
function MODS_10H()
	local reg_addr 
	local reg_num 
	local value 
	local i 

	g_RspCode = RSP_OK 

	if (g_RxCount < 11) then
		g_RspCode = RSP_ERR_VALUE  --数据值域错误
		goto err_ret 
	end

	reg_addr = g_bin[3] * 256 + g_bin[4]   --寄存器号
	reg_num = g_bin[5] * 256 + g_bin[6]      --寄存器个数

	for i = 1, reg_num, 1 do
		value = g_bin[8 + 2 * i] * 256 + g_bin[8 + 2 * i + 1]
		if (WriteRegValue_06H(reg_addr, value) ~= 0) then
			g_RspCode = RSP_ERR_REG_ADDR  --寄存器地址错误
			break 
		end
		reg_addr = reg_addr + 1
	end
	
::err_ret::
	if (g_bin[1] ~= 0x00) then --00广播地址不应答, FF地址应答Addr485
		if (g_RspCode == RSP_OK) then --正确应答
			MODS_SendAckOk()
		else
			MODS_SendAckErr(g_RspCode)  --告诉主机命令错误
		end
	end
end

--
function MODS_SendWithCRC()
    local crc

    crc = crc16_modbus(g_TxBuf, g_TxCount)
		g_TxCount = g_TxCount + 1
    g_TxBuf[g_TxCount] = crc >> 8   
		
		g_TxCount = g_TxCount + 1
    g_TxBuf[g_TxCount] = crc  
end

function MODS_SendAckErr(_ucErrCode)
    g_TxCount = 1
    g_TxBuf[g_TxCount] = g_bin[1]  --485地址
		g_TxCount = g_TxCount + 1
    g_TxBuf[g_TxCount] = g_bin[2] | 0x80 --异常的功能码
		g_TxCount = g_TxCount + 1
    g_TxBuf[g_TxCount] = _ucErrCode --错误代码(01,02,03,04)
    
		MODS_SendWithCRC()
end

function MODS_SendAckOk(void)
    local i

    g_TxCount = 0
    for i = 1, 6, 1 do
				g_TxCount = g_TxCount + 1
        g_TxBuf[g_TxCount] = g_bin[i]
    end
    MODS_SendWithCRC()
end

--显示标题
function DispTitle(str)	
	lcd_disp_str(0, 0, str, 24, 0xFFFF, 0x0014, 240, 1)	
end

--显示寄存器数据
function DispResult()
	local err_bg = 0xFFE0  --错误背景色
	local ok_bg = 0xC7F9 --ok背景色
	local color	
	local buf
	local bg = RGB565(255,255,255)
	
	--显示DO
	x = 5
	y = 30
	color = RGB565(150,150,150)
	lcd_disp_str(x, y, "DO", 16, color, bg, 32, 1)		
	x = x + 40	
	for i = 1,8,1 do
		if (REG01_DATA[i] == 0) then
			color = RGB565(150,150,150)
		else
			color = RGB565(255,0,0)
		end
		lcd_disp_str(x, y, "●", 16, color, bg, 16, 1)		
		x = x + 20
	end
	
	--显示DI
	x = 5
	y = y + 20
	color = RGB565(150,150,150)
	lcd_disp_str(x, y, "DI", 16, color, bg, 32, 1)		
	x = x + 40			
	for i = 1,8,1 do
		if (REG02_DATA[i] == 0) then
			color = RGB565(150,150,150)
		else
			color = RGB565(255,0,0)
		end
		lcd_disp_str(x, y, "●", 16, color, bg, 16, 1)
		x = x + 20		
	end
	
end

main()

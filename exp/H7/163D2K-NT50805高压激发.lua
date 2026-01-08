--F01=10D6-7D4, VGNORMAL() 
--F02=1614, VG1614() 
--F03=88, VG88() 

-- 01h 开启VGH高量程， 03h关，83h开
-- 05h VGH 默认14h 10V    16 07h 8V 0Ah
-- 06h VGL 默认-8 0D   -14 2B
-- 地址0x46

function VGNORMAL()
	I2C_InitSlave(400000)

	-- Unlock
	I2C_WriteData(0x46, "\x20\x88", 1)

	-- vgh 10.6
	I2C_WriteData(0x46, "\x01\x03", 1)
	I2C_WriteData(0x46, "\x05\x17", 1)

	-- vgl-7.4
	I2C_WriteData(0x46, "\x06\x0D", 1)
	-- MTP
	I2C_WriteData(0x46, "\xFF\x0A", 1)

end

function VG1614()
    I2C_InitSlave(400000)

	-- Unlock
	I2C_WriteData(0x46, "\x20\x88", 1)

	-- vgh 16
    I2C_WriteData(0x46, "\x05\x00", 1)
	I2C_WriteData(0x46, "\x01\x83", 1)
	I2C_WriteData(0x46, "\x05\x07", 1)

	-- vgl-14
	I2C_WriteData(0x46, "\x06\x2B", 1)
	-- MTP
	I2C_WriteData(0x46, "\xFF\x80", 1)

end

function VG88()
    I2C_InitSlave(400000)

	-- Unlock
	I2C_WriteData(0x46, "\x20\x88", 1)

	-- vgh 8
	I2C_WriteData(0x46, "\x01\x03", 1)
	I2C_WriteData(0x46, "\x05\x0A", 1)

	-- vgl-14
	I2C_WriteData(0x46, "\x06\x0D", 1)
	-- MTP
	I2C_WriteData(0x46, "\xFF\x80", 1)
end


-- ====================================函数区===================================
--写数据
function I2C_WriteData(addr, data, stop)
	local str
	local ack
	local i
	local len
	local err
	
	err = string.format("I2C send 0x%02X, %s", addr, bin2hex(data))
	
	i2c_bus("start")	
	ack = i2c_bus("send", addr)
	if (ack ~= 0) then
		err = err.." error"
		goto quit
	end
	
	ack = i2c_bus("send", data)
	if (ack ~= 0) then
		err = err.." error"
		goto quit
	end	
	
	err = err.." ok"
::quit::
  if (stop == nil) then
		i2c_bus("stop")
	else
		if (stop == 1) then
			i2c_bus("stop")
		end
	end
	print(err)
end

--读数据,芯片地址， 个数，显示宽度
function I2C_ReadData(addr, num, dispwidth)
	local str
	local ack
	local i
	local err
	local rd
	
	err = string.format("I2C read 0x%02X, %d", addr + 1, num)
	
	i2c_bus("start")	
	ack = i2c_bus("send", addr | 1)
	if (ack ~= 0) then
		err = err.." error"
		print(err)
		goto quit
	end

	rd = i2c_bus("recive", num)
	i2c_bus("stop")

	err = err.." ok"
	-- print(err)
    
    
	-- print_hex(rd, dispwidth, 0)
	
::quit::
	i2c_bus("stop")

    return string.byte(rd)
end

--读数据,芯片地址， 个数，显示宽度
function I2C_SetAutoDelay(on)
	i2c_bus("set_auto_delay", on)
end


function I2C_ScanDevice(freq)
	local i
	local re
	local str
	
	beep()
	
	I2C_InitSlave(freq)
	
	print("I2C...")
	
	for i = 0,255,2 do
		re = i2c_bus("check", i)
		if (re == 0) then
			str = string.format("0x%02X : ACK OK", i)			
			print(str)
		end
		delayms(5)
	end
	
	print("END")
end

--初始化I2C总线(从站)，频率
function I2C_InitSlave(freq)
	local str
	
	i2c_bus("init",freq)
	
	str = string.format("I2C FRE %dKHz", freq / 1000)
	print(str)
end


function bin2hex(bin)
	local s
	local i

	s = ""
	for i=1,#bin,1 do
		s = s..string.format("%02X ", string.byte(bin,i))
	end
	return s
end

function read_i16(b1, b2) 
    assert (0 <= b1 and b1 <= 0xff) 
    assert (0 <= b1 and b2 <= 0xff) 
    local mask = (1 << 15) 
    local res = (b1 << 8) | (b2 << 0) 
    return (res ~ mask) - mask 
end 

function read_i24(b1, b2, b3) 
    assert (0 <= b1 and b1 <= 0xff) 
    assert (0 <= b1 and b2 <= 0xff) 
		
    local mask = (1 << 23) 
    local res = (b1 << 16) | (b2 << 8)  | (b3 << 0) 
    return (res ~ mask) - mask 
end 


-- =======================================main===============================================

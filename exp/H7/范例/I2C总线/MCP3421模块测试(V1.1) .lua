--F01=自动检测, AutoTest()
--F02=测试16bit, TestOnce()
--F03=测试18bit, TestOnce18()

print("MCP3421模块测试程序V1.1")

write_reg16(0x01FF,2) --adc模式2
	
set_tvcc(3.3)  -- 5V供电
i2c_bus("init", 100000) --100k总线

dac_on() --开启DAC电源
dac_curr(10000) --设置DAC输出电流uA
beep()

--失败
function PrintError(void)
	print("-------测试失败----------")
	beep(5,5,3)
end

--成功
function PrintOk(void)
	print("-------测试成功----------")
	beep()
end

--ADC芯片配置字 16bit, 增益8 */
MCP3421_CFG_BYTE = ((1 << 4) | (2 << 2) | (3 << 0))
function MCP3421_WriteCfg(cfg)
	i2c_bus("start")	
	ack = i2c_bus("send", 0xD0 | 0)	 --写
	ack = i2c_bus("send", cfg)	 --写
	i2c_bus("stop")	
end

function MCP3421_ReadData(void)
	local rd
	
	i2c_bus("start")	
	ack = i2c_bus("send", 0xD0 | 1)	 --读
	rd = i2c_bus("recive", 3)
	i2c_bus("stop")
	
	return string.byte(rd, 1, 3) 
end

function MCP3421_ReadData18(void)
	local rd
	
	i2c_bus("start")	
	ack = i2c_bus("send", 0xD0 | 1)	 --读
	rd = i2c_bus("recive", 4)
	i2c_bus("stop")
	
	return string.byte(rd, 1, 4) 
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

--测试一次
function TestOnce(void)	
	volt = read_analog(4)
	curr = read_analog(5)
	str = string.format("电压 %0.1fV 电流 %0.1fmA", volt, curr)
	print(str)
	
	MCP3421_WriteCfg(MCP3421_CFG_BYTE)
	delayms(150)
	
	b0,b1,b2 = MCP3421_ReadData()	
	adc = read_i16(b0, b1)
	str = string.format("adc = %d cfg = 0x%02X", adc, b2)
	print(str)
	
	if (b2 == 0x1B and adc > 12781 - 35 and adc < 12781 + 20) then
		if (curr < 20.0) then 
			PrintOk()
		else
			print("电流过大(< 20mA)")
			PrintError()
		end
	else
		PrintError()
	end	
end

--18bit
function TestOnce18(void)	
	volt = read_analog(4)
	curr = read_analog(5)
	str = string.format("电压 %0.1fV 电流 %0.1fmA", volt, curr)
	print(str)
	
	MCP3421_WriteCfg(((1 << 4) | (3 << 2) | (3 << 0)))
	delayms(350)
	
	b0,b1,b2,b3 = MCP3421_ReadData18()	
	adc = read_i24(b0, b1, b2)
	str = string.format("adc = %d cfg = 0x%02X", adc, b3)
	print(str)
	
	if (b3 == 0x1F and adc > 51085 - 100  and adc < 51085 + 100 ) then
		PrintOk()
	else
		PrintError()
	end	
end

--自动检测插入后测试
function AutoTest(void)
	local now_curr = 0
	local count = 0
	local inserted = 0
	local key

	print("开始自动测试") delayms(50)
	write_reg16(0x01FF, 2)	--ADC切换到低速多通道扫描模式
	
	
	while(get_key() > 0) do end 
	
	while(1)
	do
		now_curr = read_analog(5)  --TVCC电流
		
		if (inserted == 0) then
			if (now_curr > 10) then
				delayms(50)
				
				TestOnce() --测试一次
				
				inserted = 1
				count = count + 1
				print("已测试", count)
			end
		else
			if (now_curr < 5) then
				inserted = 0
			end
		end
		
		delayms(100)
	    
		--按任意键退出循环
		key = get_key()
		if (key > 0) then
			print("已退出自动测试", count)
			return
		end	    
	end 
end



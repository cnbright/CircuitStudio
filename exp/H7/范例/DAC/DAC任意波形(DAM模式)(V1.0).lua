--F01=波形发生5次频率100kHz,GenWave(5, 100000)  beep()
--F02=停止波形,StopWave() beep()

print("DAC任意波形发生器(DMA版本)V1.0")
print("最高采样频率5Msps")

dac_on() 		--开启DAC电源
dac_volt(0) --设置DAC输出电压
beep()

--准备数据(载入文件时执行一次)
function PrepareData()
	--将数组元素转换为mv电压值(如果数组已经是mv电压值，则需删除掉	
	for i = 1, #Talbe1, 1 do
		Talbe1[i] = cacul(0, 0, 255, 3300, Talbe1[i])	--电压关系0代表0v  255代表3300mv
		print(Talbe1[i])
	end
	
	--将mv数组转化为uint16型二进制字符串(小端模式) g_dac_buf
	g_dac_buf = "" 
	for i = 1, #Talbe1, 1 do
		g_dac_buf = g_dac_buf..dac_volt2dac(Talbe1[i])		
	end
	
end

--根据2点直线方程求值
function cacul(x1,y1,x2,y2,x)
	local ff

	if (x2 == x1) then
		ff = 0
	else
		ff = y1 + ((y2 - y1) * (x - x1)) / (x2 - x1)
	end
	return ff
end

--产生波形，n次数，us间隔
function GenWave(n, freq)	
	if (freq > 5000000) then
		print("采样频率大于5M, 操作终止")
		return
	end

	str = string.format("产生波形 %d 次, 采样频率 %d Hz, 样本数 %d", n, freq, #Talbe1)
	print(str)
	
	dac_wave_start(g_dac_buf, freq, n)
	print("lua执行结束, DMA进行中...")
end

--停止波形
function StopWave()
	print("停止波形DMA (DAC电源仍然打开)")
	dac_wave_stop()	
end

--波形数组(可任意添加, 自动计算个数)
Talbe1 = 
{
	154,
	180,
	175,
	204,
	220,
	215,
	250,
	153,
	50,
	70,
	90,
	106,
	112,
	143,
	75,
	88,
	99,
	125,
	135,
	55 ,
	203,
	55 ,
	89 ,
	56 ,
	76 ,
	99 ,
	12 ,
	108,
	80 ,
	60 ,
	70 ,
	44 ,
	55 ,
	12 ,
	11 ,
	10 ,
	80 ,
	106,
	106,
	106,
	106,
}

PrepareData() --准备数据



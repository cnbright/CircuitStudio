--以下快捷方式将显示在PC软件界面-------------
--F01=CANFD1初始化,CANFD_VarInit(FDCAN1_BASE)
--F02=CANFD2初始化,CANFD_VarInit(FDCAN2_BASE)
--F03=CANFD工作模式,CANFD_Mode()
--F04=CANFD波特率,CANFD_Bitrate()
--F05=CANFD过滤器,CANFD_Filter()
--F06=CANFD接收RxBufferFIFO,CANFD_Receive()
--F07=CANFD发送TxEventFIFO,CANFD_Transmit()
--F08=CANFD错误状态,CANFD_ErrorStatus()


FDCAN1_BASE = 0x4000A000
FDCAN2_BASE = 0x4000A400

local RxCount = 0
local FDCAN_CCU_BASE = 0x4000A800
local SRAMCAN_BASE = 0x4000AC00
local CanDataSize = {8,12,16,20,24,32,48,64}
local sA = "==================================================================="
local sB = "-------------------------------------------------------------------"

-- 初始化变量
function CANFD_VarInit(FDCAN_BASE)
    local reg

	pg_init()  --配置SWD硬件接口
	reg = pg_swd("JTAG2SWD")
	print(string.format("\r\nIDCODE = 0x%08X", reg))
	if (reg == 0) then
		print(string.format("未识别到ARM芯片"))
	end

	FDCAN1_CREL = FDCAN_BASE + 0x000
	FDCAN1_ENDN = FDCAN_BASE + 0x004         
	FDCAN1_RESERVED1 = FDCAN_BASE + 0x008
	FDCAN1_DBTP = FDCAN_BASE + 0x00C
	FDCAN1_TEST = FDCAN_BASE + 0x010
	FDCAN1_RWD = FDCAN_BASE + 0x014
	FDCAN1_CCCR = FDCAN_BASE + 0x018
	FDCAN1_NBTP = FDCAN_BASE + 0x01C
	FDCAN1_TSCC = FDCAN_BASE + 0x020
	FDCAN1_TSCV = FDCAN_BASE + 0x024
	FDCAN1_TOCC = FDCAN_BASE + 0x028
	FDCAN1_TOCV = FDCAN_BASE + 0x02C
	FDCAN1_RESERVED2 = FDCAN_BASE + 0x030
	FDCAN1_ECR = FDCAN_BASE + 0x040
	FDCAN1_PSR = FDCAN_BASE + 0x044
	FDCAN1_TDCR = FDCAN_BASE + 0x048
	FDCAN1_RESERVED3 = FDCAN_BASE + 0x04C
	FDCAN1_IR = FDCAN_BASE + 0x050
	FDCAN1_IE = FDCAN_BASE + 0x054
	FDCAN1_ILS = FDCAN_BASE + 0x058
	FDCAN1_ILE = FDCAN_BASE + 0x05C
	FDCAN1_RESERVED48 = FDCAN_BASE + 0x060
	FDCAN1_GFC = FDCAN_BASE + 0x080
	FDCAN1_SIDFC = FDCAN_BASE + 0x084
	FDCAN1_XIDFC = FDCAN_BASE + 0x088
	FDCAN1_RESERVED5 = FDCAN_BASE + 0x08C
	FDCAN1_XIDAM = FDCAN_BASE + 0x090
	FDCAN1_HPMS = FDCAN_BASE + 0x094
	FDCAN1_NDAT1 = FDCAN_BASE + 0x098
	FDCAN1_NDAT2 = FDCAN_BASE + 0x09C
	FDCAN1_RXF0C = FDCAN_BASE + 0x0A0
	FDCAN1_RXF0S = FDCAN_BASE + 0x0A4
	FDCAN1_RXF0A = FDCAN_BASE + 0x0A8
	FDCAN1_RXBC = FDCAN_BASE + 0x0AC
	FDCAN1_RXF1C = FDCAN_BASE + 0x0B0
	FDCAN1_RXF1S = FDCAN_BASE + 0x0B4
	FDCAN1_RXF1A = FDCAN_BASE + 0x0B8
	FDCAN1_RXESC = FDCAN_BASE + 0x0BC
	FDCAN1_TXBC = FDCAN_BASE + 0x0C0
	FDCAN1_TXFQS = FDCAN_BASE + 0x0C4
	FDCAN1_TXESC = FDCAN_BASE + 0x0C8
	FDCAN1_TXBRP = FDCAN_BASE + 0x0CC
	FDCAN1_TXBAR = FDCAN_BASE + 0x0D0
	FDCAN1_TXBCR = FDCAN_BASE + 0x0D4
	FDCAN1_TXBTO = FDCAN_BASE + 0x0D8
	FDCAN1_TXBCF = FDCAN_BASE + 0x0DC
	FDCAN1_TXBTIE = FDCAN_BASE + 0x0E0
	FDCAN1_TXBCIE = FDCAN_BASE + 0x0E4
	FDCAN1_RESERVED62 = FDCAN_BASE + 0x0E8
	FDCAN1_TXEFC = FDCAN_BASE + 0x0F0
	FDCAN1_TXEFS = FDCAN_BASE + 0x0F4
	FDCAN1_TXEFA = FDCAN_BASE + 0x0F8
	FDCAN1_RESERVED7 = FDCAN_BASE + 0x0FC
end

-- 工作模式
function CANFD_Mode()
	local readvalue
	local string1
	local CCCR_DAR = {"禁止自动重发","使能自动重发"}
	local CCCR_TXP = {"一帧传输成功后, 下帧传输前延迟2个bit时间","一帧传输成功后, 下帧传输不做2个bit时间延迟"}
	local CCCR_PXHD = {"禁止协议异常处理","使能协议异常处理"}
	local FD_BRS = {"数据通信阶段和仲裁阶段波特率可变","数据通信阶段和仲裁阶段波特率不可变","波特率模式配置错误","经典CAN模式"}

	readvalue = pg_read32(FDCAN1_CCCR)
	print(sA)
	print("基础参数           |当前状态                                      |")
    print(sB)

	FDCAN1_CCCR_DAR1 = readvalue & 0x00000070  -- 0 表示使能自动重发，1 表示禁止
	if(FDCAN1_CCCR_DAR1 == 0x00000070) then
		print(string.format("FDCAN1_CCCR_DAR1   |%-46s|", CCCR_DAR[1]))
	else
		print(string.format("FDCAN1_CCCR_DAR1   |%-46s|", CCCR_DAR[2]))
	end                  

	FDCAN1_CCCR_TXP = readvalue & 0x00007000   -- 1 表示一帧传输成功后，下帧传输前延迟2个bit时间， 0 表示禁止
	if(FDCAN1_CCCR_TXP == 0x00007000) then
		print(string.format("FDCAN1_CCCR_TXP    |%-46s|", CCCR_TXP[1]))
	else
		print(string.format("FDCAN1_CCCR_TXP    |%-46s|", CCCR_TXP[2]))
	end

	FDCAN1_CCCR_PXHD = readvalue & 0x00001000  -- 1 表示禁止协议异常处理，0 表示使能协议异常处理
	if(FDCAN1_CCCR_PXHD == 0x00001000) then
		print(string.format("FDCAN1_CCCR_PXHD   |%-46s|", CCCR_PXHD[1]))
	else
		print(string.format("FDCAN1_CCCR_PXHD   |%-46s|", CCCR_PXHD[2]))
	end

	FDCAN1_FRAME_FD_BRS = readvalue & 0x00000300  -- 11 表示CANFD可变波特率，01表示CANFD波特率不可变，00表示经典CAN模式
	if(FDCAN1_FRAME_FD_BRS == 0x00000300) then
		print(string.format("FDCAN1_FRAME_FD_BRS|%-46s|", FD_BRS[1]))
	elseif(FDCAN1_FRAME_FD_BRS == 0x00000100) then
		print(string.format("FDCAN1_FRAME_FD_BRS|%-46s|", FD_BRS[2]))
	elseif(FDCAN1_FRAME_FD_BRS == 0x00000000) then
		print(string.format("FDCAN1_FRAME_FD_BRS|%-46s|", FD_BRS[3]))
	else 
		print(string.format("FDCAN1_FRAME_FD_BRS|%-46s|", FD_BRS[4]))
	end

	FDCAN1_CCCR_TEST = readvalue & 0x00000080   --  1 表示使能测试模式， 0 表示禁止 
	FDCAN1_CCCR_MON  = readvalue & 0x00000020   --  1 表示开启总线监测模式， 0 表示禁止
	FDCAN1_CCCR_ASM  = readvalue & 0x00000004   --  1 表示使能限制模式，0 表示禁止
	readvalue = pg_read32(FDCAN1_TEST)
	FDCAN1_TEST_LBCK  = readvalue & 0x00000010  -- 1 表示使能回环模式 0 表示禁止

	if((FDCAN1_CCCR_TEST == 0) and (FDCAN1_CCCR_MON == 0) and (FDCAN1_TEST_LBCK == 0) and (FDCAN1_CCCR_ASM == 0)) then
		string1 = "正常模式"
	elseif((FDCAN1_CCCR_TEST == 0) and (FDCAN1_CCCR_MON == 0) and (FDCAN1_TEST_LBCK == 0) and (FDCAN1_CCCR_ASM == 0x00000004)) then
		string1 = "限制模式"

	elseif((FDCAN1_CCCR_TEST == 0) and (FDCAN1_CCCR_MON == 0x00000020) and (FDCAN1_TEST_LBCK == 0) and (FDCAN1_CCCR_ASM == 0)) then
		string1 = "总线监测模式"

	elseif((FDCAN1_CCCR_TEST == 0x00000080) and (FDCAN1_CCCR_MON == 0x000000200) and (FDCAN1_TEST_LBCK == 0x00000010) and (FDCAN1_CCCR_ASM == 0)) then
		string1 = "内部回环模式"

	elseif((FDCAN1_CCCR_TEST == 0x00000080) and (FDCAN1_CCCR_MON == 0) and (FDCAN1_TEST_LBCK == 0x00000010) and (FDCAN1_CCCR_ASM == 0)) then
		string1 = "外部回环模式"
	end

    print(sA)
	print(string.format("工作模式           |%-46s|", string1))
    print("----------+--------+------------+------------+----------+----------")
    print("          | 正常   | 限制       |  总线检测  | 内部回环 | 外部回环|")
    print("CCCR.TEST |   0    |     0      |     0      |    1     |    1    |")
    print("CCCR.MON  |   0    |     0      |     1      |    1     |    0    |")
    print("TEST.LBCK |   0    |     0      |     0      |    1     |    1    |")
    print("CCCR.ASM  |   0    |     1      |     0      |    0     |    0    |")
    print(sB)
    print("正常模式以外都是测试模式，只能用于生产测试或自测以及校准单元      |")
    print(sB)
    print("限制模式:消息发送单元无法及时从消息RAM读取数据或者时钟校准激活, 自|")
    print("         动进入限制模式。在这种模式下，应用程序测试不同的比特率， |")
    print("         并在应用程序收到有效的帧之后退出受限操作模式只要FDCAN处于|")
    print("         受限操作模式, FDCAN_TX引脚就处于隐性状态。 显性位被传输，|")
    print("         以此确认接收到有效帧。                                   |")
    print("总线检测:为了分析总线上的通信而又不受显性位传输的影响,总线监视模式|")
    print("         下，FDCAN仅在总线上发送隐性位。                          |")
    print("内部回环:用于硬件自检, FDCAN_RX引脚与FDCAN断开连接，并且FDCAN_TX引|")
    print("         脚保持隐性                                               |")
    print("外部回环:用于硬件自检，可以自发自收，FDCAN_RX引脚与FDCAN断开连接  |")
    print(sB)
end

--时间特性
function CANFD_Bitrate()
	local NominalBitrate
	local DataBitrate
	local NominalBitratef
	local DataBitratef
	local readvalue

	readvalue = pg_read32(FDCAN1_NBTP)
	FDCAN1_NBTP_NSJW = ((readvalue & 0x74000000 )>>25) + 1   -- 用于动态调节，数值应该比NTSEG1和NTSEG2小
	FDCAN1_NBTP_NBRP = ((readvalue & 0x00FF0000)>>16) + 1    -- 获取CAN时钟分频设置
	FDCAN1_NBTP_NTSEG1 = ((readvalue & 0x0000FF00) >>8) + 1  -- 对应 Pro_Seg + Phase_Seg1
	FDCAN1_NBTP_NTSEG2 = ((readvalue & 0x0000007f)) + 1      -- 对应 Phase_Seg1

	print(sA)
	print("Sync_Seg|  Prop_Seg  |   Phase_Seg1    | Phase_Seg2               |")
	print(sB)
	print("   1    |  NominalTimeSeg1(NTSE1)      | NominalTimeSeg1(NTSE2)   |")
	print(sB)
	print("   1    |  DataTimeSeg1(DTSE1)         | DataTimeSeg2(DTSE2)      |")
	print(sB)

	NominalBitrate = 20000000/FDCAN1_NBTP_NBRP/(1+FDCAN1_NBTP_NTSEG1+ FDCAN1_NBTP_NTSEG2)
	print(string.format("仲裁波特率 = 20MHz/Pre/(1+NTSE1+NTSE2) = %5.3fMHz                 |", NominalBitrate/1000000))
	print(string.format("采样点位置 = (1+NTSE1)/(1+NTSE1+NTSE2) = %4.1f%%                    |", FDCAN1_NBTP_NTSEG1*100.0/(FDCAN1_NBTP_NTSEG1 + FDCAN1_NBTP_NTSEG2)))

	NominalBitratef = (20000000 - NominalBitrate *(1+FDCAN1_NBTP_NTSEG1+ FDCAN1_NBTP_NTSEG2) * FDCAN1_NBTP_NBRP) * 1000/20000000
	print(string.format("时钟误差度(20MHz) = %4.1f%%                                         |", NominalBitratef))

	print(sB)
	print(string.format("仲裁阶段NominalSyncJumpWidth(范围1-128)|%-26d|", FDCAN1_NBTP_NSJW))  -- 加入范围和图形效果
	print(string.format("仲裁阶段NominalPrescaler(范围1-512)    |%-26d|", FDCAN1_NBTP_NBRP))
	print(string.format("仲裁阶段NominalTimeSeg1(范围2-256)     |%-26d|", FDCAN1_NBTP_NTSEG1))
	print(string.format("仲裁阶段NominalTimeSeg2(范围2-128)     |%-26d|", FDCAN1_NBTP_NTSEG2))
	print(sB)

	readvalue = pg_read32(FDCAN1_DBTP)
	FDCAN1_DBTP_DSJW = (readvalue & 0x0000000f) + 1        -- 用于动态调节，数值应该比NTSEG1和NTSEG2小
	FDCAN1_DBTP_DBRP = ((readvalue & 0x001F0000)>>16) + 1  -- 获取CAN时钟分频设置
	FDCAN1_DBTP_DTSEG1 = ((readvalue & 0x00001F00)>>8) + 1 -- 对应 Pro_Seg + Phase_Seg1
	FDCAN1_DBTP_DTSEG2 = ((readvalue & 0x000000F0)>>4) + 1 -- 对应 Phase_Seg1

	DataBitrate = 20000000/FDCAN1_DBTP_DBRP/(1+FDCAN1_DBTP_DTSEG1+ FDCAN1_DBTP_DTSEG2)

	print(string.format("仲裁波特率 = 20MHz/Pre/(1+DTSEG1+DTSEG2) = %5.3fMHz               |", DataBitrate/1000000))
	print(string.format("采样点位置 = (1+DTSEG1)/(1+DTSEG1+DTSEG2) = %4.1f%%                 |", FDCAN1_DBTP_DTSEG1*100.0/(FDCAN1_DBTP_DTSEG1 + FDCAN1_DBTP_DTSEG2)))

	DataBitratef = (20000000 - DataBitrate *(1+FDCAN1_DBTP_DTSEG1+ FDCAN1_DBTP_DTSEG2) * FDCAN1_DBTP_DBRP) * 1000/20000000
	print(string.format("时钟误差度(20MHz) = %4.1f%%                                         |", DataBitratef))

	print(sB)
	print(string.format("数据阶段DataSyncJumpWidth(范围1-16)    |%-26d|", FDCAN1_DBTP_DSJW))
	print(string.format("数据阶段DataPrescaler(范围1-32)        |%-26d|", FDCAN1_DBTP_DBRP))
	print(string.format("数据阶段DataTimeSeg1(范围1-32)         |%-26d|", FDCAN1_DBTP_DTSEG1))
	print(string.format("数据阶段DataTimeSeg2(范围1-16)         |%-26d|", FDCAN1_DBTP_DTSEG2))
    print("-------------------------------------------------------------------")
end

--CANFD帧数据接收
function CANFD_Filter()
	local readvalue
	local SFEC
	local EFEC

	RxCount = 0

	readvalue = pg_read32(FDCAN1_SIDFC) 
	FDCAN1_StandardFilterSA = SRAMCAN_BASE + (readvalue & 0x0000fffc) -- 32bit addr
	FDCAN1_StandardFilterSANbr = (readvalue & 0x00ff0000) >> 16

	readvalue = pg_read32(FDCAN1_XIDFC)
	FDCAN1_ExtendedFilterSA = SRAMCAN_BASE + (readvalue & 0x0000fffc) -- 32bit addr
	FDCAN1_ExtendedFilterSANbr = (readvalue & 0x00ff0000) >> 16

	print(sA)
	print(string.format("|0x%-9x| 11bit标准ID过滤  | 字节范围(0-128)*4                |", FDCAN1_StandardFilterSA))
	print(string.format("|           | ID过滤个数:%-6d| 元素范围0-128                    |", FDCAN1_StandardFilterSANbr))
	print(sB)
	print("|31                  24|23            16|15         8| 7         0|")
	print(sB)
	print("|SFT[1:0]|SFEC[2:0]|     SFID1[10:0]    |Res.|    SFID2[10:0]     |")
	print(sB)

	while (FDCAN1_StandardFilterSANbr > 0)
	do
		FDCAN1_StandardFilterSANbr = FDCAN1_StandardFilterSANbr - 1
		readvalue = pg_read32(FDCAN1_StandardFilterSA)
		SFEC = (readvalue & 0x38000000)>>27
		if(SFEC == 7) then
			RxCount = RxCount + 1
		end
		print(string.format("|%-8d|%-9d|0x%-18x|Res.|0x%-18x|", 
				(readvalue & 0xC0000000)>>30, (readvalue & 0x38000000)>>27, (readvalue & 0x07FF0000)>>16, readvalue & 0x000007FF))
		FDCAN1_StandardFilterSA = FDCAN1_StandardFilterSA + 4
		print(sB)
	end

	print("SFT[1:0]    00范围过滤，从SFID1到SFID2                            |")
	print("            01专用ID过滤，使用SFID1或SFID2                        |")
	print("            10屏蔽过滤，SFID1 = filter, SFID2 = mask              |")
	print("            11关闭过滤，同SFEC = 000                              |")
	print("SFEC[2:0]   000关闭元素过滤                                       |")
	print("            001如果匹配，存储消息到Rx FIFO0                       |")
	print("            010如果匹配，存储消息到Rx FIFO1                       |")
	print("            011如果匹配，则拒绝此ID消息                           |")
	print("            100如果匹配，设置优先级                               |")
	print("            101如果匹配，设置优先级并存储到Rx FIFO0               |")
	print("            110如果匹配，设置优先级并存储到Rx FIFO1               |")
	print("            111忽略SFT[1:0], 存储消息到Rx Buffer或者作为调试消息  |")
	print("SFID1[10:0] 存储第1个标准ID过滤元素，当SFEC = 111，定义要存储到   |")
	print("            Rx Buffer或者作为调试的消息ID                         |")
	print("SFID2[10:0] SFEC=001...110，SFID2[10:0]存储第2个标准ID过滤元      |")
	print("            SFEC=111 Rx Buffer或调试消息，作用下面的bit解释       |")
	print("SFID2[10:9] 00 存储消息到Rx buffer                                |")
	print("            01 Debug messag A                                     |")
	print("            10 Debug messag B                                     |")
	print("            11 Debug messag C                                     |")
	print("SFID2[8:6]  控制过滤事件引脚                                      |")
	print("SFID2[5:0]  设置相对Rx Buffer首地址的偏移                         |")


	print(sA)
	print(string.format("|0x%-9x| 29bit扩展ID过滤  | 字节范围(0-128)*4                |", FDCAN1_ExtendedFilterSA))
	print(string.format("|           | ID过滤个数:%-6d| 元素范围0-64                     |", FDCAN1_ExtendedFilterSANbr))
	print(sB)
	print("|31        30       29|28                                        0|")
	print(sB)
	print("| EFEC[2:0]           |              EFID1[28:0]                  |")
	print(sB)
	print("| EFTI[1:0]|Reserved  |              EFID2[28:0]                  |")
	print(sB)

	while (FDCAN1_ExtendedFilterSANbr > 0)
	do
		FDCAN1_ExtendedFilterSANbr = FDCAN1_ExtendedFilterSANbr - 1
		readvalue = pg_read32(FDCAN1_ExtendedFilterSA)
		EFEC = (readvalue & 0xe0000000)>>29
		if(EFEC == 7) then
			RxCount = RxCount + 1
		end
		print(string.format("|%-21d|0x%-41x|", (readvalue & 0xe0000000)>>29,  readvalue & 0x1FFFFFFF))
		readvalue = pg_read32(FDCAN1_ExtendedFilterSA+4)
		print(string.format("|%-21d|0x%-41x|", (readvalue & 0xc0000000)>>30,  readvalue & 0x1FFFFFFF))
		FDCAN1_ExtendedFilterSA = FDCAN1_ExtendedFilterSA + 8
		print(sB)
	end

	print("EFEC[2:0]   000Close Filter                                       |")
	print("            001如果匹配，存储消息到Rx FIFO0                       |")
	print("            010如果匹配，存储消息到Rx FIFO1                       |")
	print("            011如果匹配，拒绝此ID消息                             |")
	print("            100如果匹配，设置优先级                               |")
	print("            101如果匹配，设置优先级并存储消息到Rx FIFO0           |")
	print("            110如果匹配，设置优先级并存储消息到Rx FIFO1           |")
	print("            111存储消息到Rx Buffer，忽略EFT[1:0]的配置            |")
	print("EFID1[28:0] 储第1个扩展ID过滤元素，当EFEC = 111，定义要存储到     |")
	print("            Rx Buffer或者作为调试的消息ID                         |")
	print("EFT[1:0]    00范围过滤，从EF1ID到EF2ID                            |")
	print("            01专用ID过滤，使用EF1ID或EF2ID                        |")
	print("            10屏蔽过滤，EF1ID = filter, EF2ID = mask              |")
	print("            11范围过滤，从EF1ID到EF2ID , FDCAN_XIDAM屏蔽机制未使用|")
	print("EFID2[28:0] EFEC=001...110，EFID2[10:0]存储第2个扩展ID过滤元素    |")
	print("            EFEC=111 Rx Buffer或调试消息，作用下面的bit解释       |")
	print("EFID2[10:9] 00 存储消息到Rx buffer                                |")
	print("            01 Debug messag A                                     |")
	print("            10 Debug messag B                                     |")
	print("            11 Debug messag C                                     |")
	print("EFID2[8:6]  控制过滤事件引脚                                      |")
	print("EFID2[5:0]  设置相对Rx Buffer首地址的偏移                         |")
	print(sB)
end

--CANFD帧数据接收
function CANFD_Receive()
	local CanOperationMode = {"阻塞","覆盖"}
	local RXF_RF0L = {"未丢","有丢"}
	local RXF_F0F = {"未满","已满"}
	local readvalue
	local off
	local XTD
	local ID
	local RxBuffer = {}

	readvalue = pg_read32(FDCAN1_RXF0C)
	FDCAN1_RxFIFO0SA = SRAMCAN_BASE + (readvalue & 0x0000fffc) -- 32bit addr  
	FDCAN1_RxFIFO0SANbr = (readvalue & 0x007f0000) >> 16
	FDCAN1_RxFIFO0SAWarterMark = (readvalue & 0x7f000000) >> 24
	FDCAN1_RxFIFO0SAOperationMode = (readvalue & 0x80000000) >> 31

	readvalue = pg_read32(FDCAN1_RXF0S)
	FDCAN1_RxFIFO0RF0L = (readvalue & 0x02000000) >> 25
	FDCAN1_RxFIFO0F0F = (readvalue & 0x01000000) >> 24
	FDCAN1_RxFIFO0F0PI = (readvalue & 0x001F0000) >> 16 -- 0-63
	FDCAN1_RxFIFO0F0GI = (readvalue & 0x00001F00) >> 16 -- 0-63
	FDCAN1_RxFIFO0F0FL = readvalue & 0x0000003F -- 0-64

	readvalue = pg_read32(FDCAN1_RXF1C)
	FDCAN1_RxFIFO1SA = SRAMCAN_BASE + (readvalue & 0x0000fffc) -- 32bit addr  
	FDCAN1_RxFIFO1SANbr = (readvalue & 0x007f0000) >> 16
	FDCAN1_RxFIFO1SAWarterMark = (readvalue & 0x7f000000) >> 24
	FDCAN1_RxFIFO1SAOperationMode = (readvalue & 0x80000000) >> 31

	readvalue = pg_read32(FDCAN1_RXF1S)
	FDCAN1_RxFIFO1RF0L = (readvalue & 0x02000000) >> 25
	FDCAN1_RxFIFO1F0F = (readvalue & 0x01000000) >> 24
	FDCAN1_RxFIFO1F0PI = (readvalue & 0x001F0000) >> 16 -- 0-63
	FDCAN1_RxFIFO1F0GI = (readvalue & 0x00001F00) >> 16 -- 0-63
	FDCAN1_RxFIFO1F0FL = readvalue & 0x0000003F -- 0-64

	readvalue = pg_read32(FDCAN1_RXBC)
	FDCAN1_RxBufferSA = SRAMCAN_BASE + (readvalue & 0x0000fffc) -- 32bit addr  
	FDCAN1_RxBufferNDAT1 = pg_read32(FDCAN1_NDAT1)
	FDCAN1_RxBufferNDAT2 = pg_read32(FDCAN1_NDAT2)

	readvalue = pg_read32(FDCAN1_RXESC)
	FDCAN1_RxFIFO1FieldSize =  readvalue & 0x00000007 
	FDCAN1_RxFIFO0FieldSize = (readvalue & 0x00000070) >> 4  
	FDCAN1_RxBufferFieldSize = (readvalue & 0x00000700) >> 8  

	print(sA)
	print(string.format("|0x%-9x| Rx FIFO 0        | 字节范围(0-1152)*4               |", FDCAN1_RxFIFO0SA))
	print(string.format("|           | 元素个数:%-8d| 元素范围0-64                     |", FDCAN1_RxFIFO0SANbr))
	print(string.format("|           | 现有元素:%-8d|                                  |", FDCAN1_RxFIFO0F0FL))
	print(string.format("|           | 读位置:%-10d|                                  |", FDCAN1_RxFIFO0F0GI))
	print(string.format("|           | 写位置:%-10d|                                  |", FDCAN1_RxFIFO0F0PI))
	print(string.format("|           | FIFO满:%-10s|                                  |", RXF_F0F[FDCAN1_RxFIFO0F0F+1]))
	print(string.format("|           | 消息丢失:%-8s|                                  |", RXF_RF0L[FDCAN1_RxFIFO0RF0L+1]))
	print(string.format("|           | 数据域字节数:%-4d|                                  |", CanDataSize[FDCAN1_RxFIFO0FieldSize+1]))
	print(string.format("|           | 元素中断阈值:%-4d|                                  |", FDCAN1_RxFIFO0SAWarterMark))
	print(string.format("|           | 操作模式:%-8s|                                  |",CanOperationMode[FDCAN1_RxFIFO0SAOperationMode+1]))
	print(sB)
	print(string.format("|0x%-9x| Rx FIFO 1        | 字节范围(0-1152)*4               |", FDCAN1_RxFIFO1SA))
	print(string.format("|           | 元素个数:%-8d| 元素范围0-64                     |", FDCAN1_RxFIFO1SANbr))
	print(string.format("|           | 现有元素:%-8d|                                  |", FDCAN1_RxFIFO1F0FL))
	print(string.format("|           | 读位置:%-10d|                                  |", FDCAN1_RxFIFO1F0GI))
	print(string.format("|           | 写位置:%-10d|                                  |", FDCAN1_RxFIFO1F0PI))
	print(string.format("|           | FIFO满:%-10s|                                  |", RXF_F0F[FDCAN1_RxFIFO1F0F+1]))
	print(string.format("|           | 消息丢失:%-8s|                                  |", RXF_RF0L[FDCAN1_RxFIFO1RF0L+1]))
	print(string.format("|           | 数据域字节数:%-4d|                                  |", CanDataSize[FDCAN1_RxFIFO1FieldSize+1]))
	print(string.format("|           | 元素中断阈值:%-4d|                                  |", FDCAN1_RxFIFO1SAWarterMark))
	print(string.format("|           | 操作模式:%-8s|                                  |",CanOperationMode[FDCAN1_RxFIFO1SAOperationMode+1]))
	print(sB)
	print(string.format("|0x%-9x| Rx Buffer        | 字节范围(0-1152)*4               |",FDCAN1_RxBufferSA))
	print(string.format("|           | 元素个数:%-8d| 元素范围0-64                     |", RxCount))
	print(string.format("|           | 新数据:0x%08x|                                  |", FDCAN1_RxBufferNDAT1))
	print(string.format("|           | 新数据:0x%08x|                                  |", FDCAN1_RxBufferNDAT2))
	print(sB)
	print("31              24| 23               16|15        8|7            0|")
	print(sB)
	print("ESI |XTD|RTP|           ID[28:0]                                  |")
	print(sB)
	print("ANMF| FIDX[6:0]   |Res|FDF|BRS|DLC[3:0]|  TXTS[15:0]              |")
	print(sB)

	off = FDCAN1_RxFIFO0F0GI*(8 + CanDataSize[FDCAN1_RxFIFO0FieldSize+1]) + FDCAN1_RxFIFO0SA
	while (FDCAN1_RxFIFO0F0FL > 0)
	do
		FDCAN1_RxFIFO0F0FL = FDCAN1_RxFIFO0F0FL - 1

		readvalue = pg_read32(off)
		XTD = (readvalue & 0x40000000)>>30
		
		if(XTD == 0) then
			ID =  (readvalue & 0x1FFC0000)>>18
		else
			ID =  (readvalue & 0x1FFFFFFF)
		end

		print(string.format("%-4d|%-3d|%-3d|0x%-51x|", (readvalue & 0x80000000)>>31, XTD , (readvalue & 0x20000000)>>29, ID))
		print(sB)

		readvalue = pg_read32(off+4)
		print(string.format("%-4d|%-13d|Res|%-3d|%-3d|%-8d|%-26d|", 
					(readvalue & 0x80000000)>>31,  (readvalue & 0x7f000000)>>24, (readvalue & 0x00200000)>>21, (readvalue & 0x00100000)>>20, (readvalue & 0x000f0000)>>16, readvalue & 0x0000ffff))
		print(sB)

		readvalue = pg_read32(off+8)
		print(string.format("0x%-16x|0x%-18x|0x%-9x|0x%-12x|", (readvalue & 0xFF000000)>>24,  (readvalue & 0x00FF0000)>>16, (readvalue & 0x0000ff00)>>8, (readvalue & 0x000000ff)))
		print(sB)

		readvalue = pg_read32(off+12)
		print(string.format("0x%-16x|0x%-18x|0x%-9x|0x%-12x|", (readvalue & 0xFF000000)>>24,  (readvalue & 0x00FF0000)>>16, (readvalue & 0x0000ff00)>>8, (readvalue & 0x000000ff)))
		print(sB)

		FDCAN1_RxFIFO0F0GI = FDCAN1_RxFIFO0F0GI + 1
		if(FDCAN1_RxFIFO0F0GI > FDCAN1_RxFIFO0SANbr) then
			off = FDCAN1_RxFIFO0SA
		else
			off = off + CanDataSize[FDCAN1_RxFIFO0FieldSize+1] + 8
		end
	end

	off = FDCAN1_RxFIFO1F0GI*(8 + CanDataSize[FDCAN1_RxFIFO1FieldSize+1]) + FDCAN1_RxFIFO1SA
	while (FDCAN1_RxFIFO1F0FL > 0)
	do
		FDCAN1_RxFIFO1F0FL = FDCAN1_RxFIFO1F0FL - 1

		readvalue = pg_read32(off)
		XTD = (readvalue & 0x40000000)>>30
		
		if(XTD == 0) then
			ID =  (readvalue & 0x1FFC0000)>>18
		else
			ID =  (readvalue & 0x1FFFFFFF)
		end
		print(string.format("%-4d|%-3d|%-3d|0x%-51x|", (readvalue & 0x80000000)>>31, XTD , (readvalue & 0x20000000)>>29, ID))
		print(sB)
		
		readvalue = pg_read32(off+4)
		print(string.format("%-4d|%-13d|Res|%-3d|%-3d|%-8d|%-26d|", 
					(readvalue & 0x80000000)>>31,  (readvalue & 0x7f000000)>>24, (readvalue & 0x00200000)>>21, (readvalue & 0x00100000)>>20, (readvalue & 0x000f0000)>>16, readvalue & 0x0000ffff))
		print(sB)

		readvalue = pg_read32(off+8)
		print(string.format("0x%-16x|0x%-18x|0x%-9x|0x%-12x|", (readvalue & 0xFF000000)>>24,  (readvalue & 0x00FF0000)>>16, (readvalue & 0x0000ff00)>>8, (readvalue & 0x000000ff)))
		print(sB)

		readvalue = pg_read32(off+12)
		print(string.format("0x%-16x|0x%-18x|0x%-9x|0x%-12x|", (readvalue & 0xFF000000)>>24,  (readvalue & 0x00FF0000)>>16, (readvalue & 0x0000ff00)>>8, (readvalue & 0x000000ff)))
		print(sB)

		FDCAN1_RxFIFO1F0GI = FDCAN1_RxFIFO1F0GI + 1
		if(FDCAN1_RxFIFO1F0GI > FDCAN1_RxFIFO1SANbr) then
			off = FDCAN1_RxFIFO1SA
		else
			off = off + CanDataSize[FDCAN1_RxFIFO1FieldSize+1] + 8
		end
	end

	RxCount = 0
	for i=0,31, 1 do
		off = (FDCAN1_RxBufferNDAT1 & (1<<i) ) >> i 
		if(off == 1) then
			RxCount = RxCount + 1
			RxBuffer[RxCount] = i
		end
	end

	for i=0,31, 1 do
		off = (FDCAN1_RxBufferNDAT2 & (1<<i) ) >> i 
		if(off == 1) then
			RxCount = RxCount + 1
			RxBuffer[RxCount] = i + 31
		end
	end

	for i=1,RxCount, 1 do
		off = FDCAN1_RxBufferSA + RxBuffer[i] * (8 + CanDataSize[FDCAN1_RxBufferFieldSize+1])
		readvalue = pg_read32(off)
		XTD = (readvalue & 0x40000000)>>30
		
		if(XTD == 0) then
		ID =  (readvalue & 0x1FFC0000)>>18
		else
		ID =  (readvalue & 0x1FFFFFFF)
		end
	
		print(string.format("%-4d|%-3d|%-3d|0x%-51x|", (readvalue & 0x80000000)>>31, XTD , (readvalue & 0x20000000)>>29, ID))
		print(sB)

		readvalue = pg_read32(off+4)
		print(string.format("%-4d|%-13d|Res|%-3d|%-3d|%-8d|%-26d|", 
				(readvalue & 0x80000000)>>31,  (readvalue & 0x7f000000)>>24, (readvalue & 0x00200000)>>21, (readvalue & 0x00100000)>>20, (readvalue & 0x000f0000)>>16, readvalue & 0x0000ffff))
		print(sB)

		readvalue = pg_read32(off+8)
		print(string.format("0x%-16x|0x%-18x|0x%-9x|0x%-12x|", (readvalue & 0xFF000000)>>24,  (readvalue & 0x00FF0000)>>16, (readvalue & 0x0000ff00)>>8, (readvalue & 0x000000ff)))
		print(sB)

		readvalue = pg_read32(off+12)
		print(string.format("0x%-16x|0x%-18x|0x%-9x|0x%-12x|", (readvalue & 0xFF000000)>>24,  (readvalue & 0x00FF0000)>>16, (readvalue & 0x0000ff00)>>8, (readvalue & 0x000000ff)))
		print(sB)
	end

    print("ESI      0 发送节点error active                                   |")
    print("         1 发送节点error passive                                  |")
    print("XTD      0 11bit ID                                               |")
    print("         1 29bit ID                                               |")
    print("RTR      0 接收到的是数据帧                                       |")
    print("         1 接收到的是遥控帧                                       |")
    print("ID[28:0] 根据XTD，这里记录的11位或者29位ID                        |")
    print("ANNMF    0 接收到的帧和过滤索引FIDX[6:0]匹配                      |")
    print("         1 不匹配                                                 |")
    print("FIDX[6:0]过滤索引                                                 |")
    print("FDF      0 CAN Frame                                              |")
    print("         1 CANFD Frame                                            |")
    print("BRS      0 接收帧可变波特率                                       |")
    print("         1 接收帧不可变波特率                                     |")
    print("DLC[3:0] 数据长度                                                 |")
    print("RXTS[15:0]Rx时间戳                                                |")
	print(sB)
end

--时间特性
function CANFD_Transmit()
	local TxEventFIFOStatus1 = {"未满","已满"}
	local TxEventFIFOStatus2 = {"无丢包","有丢包"}
	local TxBufferMode = {"Tx FIFO","Tx queue"}
	local readvalue
	local off
	local XTD
	local ID

	readvalue = pg_read32(FDCAN1_TXEFC)
	FDCAN1_TxEventFIFOSA = SRAMCAN_BASE + (readvalue & 0x0000fffc)  -- 32bit addr
	FDCAN1_TxEventFIFOSANbr =  (readvalue & 0x003f0000) >> 16
	FDCAN1_TxEventFIFOWarterMark =  (readvalue & 0x2f000000) >> 24 

	readvalue = pg_read32(FDCAN1_TXEFS)
	FDCAN1_TxEventFIFOEFFL = readvalue & 0x0000002f
	FDCAN1_TxEventFIFOEFGI = (readvalue & 0x00001F00) >> 8 
	FDCAN1_TxEventFIFOEFPI = (readvalue & 0x001f0000) >> 16
	FDCAN1_TxEventFIFOEFF = (readvalue & 0x01000000) >> 24
	FDCAN1_TxEventFIFOTEFL = (readvalue & 0x02000000) >> 25

	readvalue = pg_read32(FDCAN1_TXEFA)
	FDCAN1_TxEventFIFOEFAI = readvalue & 0x0000001F 

	readvalue = pg_read32(FDCAN1_TXBC)
	FDCAN1_TxBufferSA = SRAMCAN_BASE + (readvalue & 0x0000fffc)  
	FDCAN1_TxBufferSANbr =  (readvalue & 0x003f0000) >> 16  
	FDCAN1_TxFIFOQueueSA = FDCAN1_TxBufferSA + FDCAN1_TxBufferSANbr*4
	FDCAN1_TxFIFOQueueNbr = (readvalue & 0x3f000000) >> 24  
	FDCAN1_TxFIFOQueueMode = (readvalue & 0x40000000) >> 30  

	readvalue = pg_read32(FDCAN1_TXFQS)
	FDCAN1_TxFIFOTFFL = readvalue & 0x0000001F   
	FDCAN1_TxFIFOTFGI = (readvalue & 0x00001F00) >> 8  
	FDCAN1_TxFIFOTFQPI = (readvalue & 0x001F0000) >> 16 
	FDCAN1_TxFIFOTFQF = (readvalue & 0x00200000) >> 21  

	readvalue = pg_read32(FDCAN1_TXESC)
	FDCAN1_TxBufferFieldSize =  readvalue & 0x00000007

	readvalue = pg_read32(FDCAN1_BASE + 0x100)
	FDCAN1_TriggerMemorySA = SRAMCAN_BASE + (readvalue & 0x0000fffc)
	FDCAN1_TriggerMemorySANbr = (readvalue & 0x003f0000) >> 16

	print(sA)
	print(string.format("|0x%-9x| Tx event FIFO    | 字节范围(0-64)*4                 |",FDCAN1_TxEventFIFOSA))
	print(string.format("|           | 元素个数:%-8d| 元素范围0-32                     |", FDCAN1_TxEventFIFOSANbr))
	print(string.format("|           | 元素中断阈值:%-4d|                                  |", FDCAN1_TxEventFIFOWarterMark))
	print(string.format("|           | 当前存入元素:%-4d|                                  |", FDCAN1_TxEventFIFOEFFL))
	print(string.format("|           | 当前读取索引:%-4d|                                  |", FDCAN1_TxEventFIFOEFGI))
	print(string.format("|           | 当前写入索引:%-4d|                                  |", FDCAN1_TxEventFIFOEFPI))
	print(string.format("|           | 缓冲状态:%-8s|                                  |", TxEventFIFOStatus1[FDCAN1_TxEventFIFOEFF+1]))
	print(string.format("|           | 元素丢包:%-8s|                                  |", TxEventFIFOStatus2[FDCAN1_TxEventFIFOTEFL+1]))
	print(string.format("|           | 读取应答:%-8d|                                  |", FDCAN1_TxEventFIFOEFAI))
	print(sB)
	print("31              24| 23                    16|15        8|7       0|")
	print(sB)
	print("ESI |XTD|RTP|           ID[28:0]                                  |")
	print(sB)
	print("MM[7:0]           |ET[1:0]|EDL    |BPS|DLC[3:0]|  TXTS[15:0]      |")
	print(sB)

	off = FDCAN1_TxEventFIFOSA
	while (FDCAN1_TxEventFIFOEFFL > 0)
	do
		FDCAN1_TxEventFIFOEFFL = FDCAN1_TxEventFIFOEFFL - 1

	readvalue = pg_read32(off)
	XTD = (readvalue & 0x40000000)>>30
	
	if(XTD == 0) then
		ID =  (readvalue & 0x1FFC0000)>>18
	else
		ID =  (readvalue & 0x1FFFFFFF)
	end

	print(string.format("%-4d|%-3d|%-3d|0x%-51x|", (readvalue & 0x80000000)>>31, XTD , (readvalue & 0x20000000)>>29, ID))
	print(sB)

	readvalue = pg_read32(off+4)
	print(string.format("%-18d|%-7d|%-7d|%-3d|%-8d|%-18d|", 
				(readvalue & 0xFF000000)>>24,  (readvalue & 0x00C00000)>>22, (readvalue & 0x00200000)>>21, (readvalue & 0x00100000)>>20, (readvalue & 0x000f0000)>>16, readvalue & 0x0000ffff))
	print(sB)

	FDCAN1_TxEventFIFOEFGI = FDCAN1_TxEventFIFOEFGI + 1
	if(FDCAN1_TxEventFIFOEFGI > FDCAN1_TxEventFIFOSANbr) then
		off = FDCAN1_TxEventFIFOSA
	else
		off = off + 8
	end
	end

    print("ESI      0 发送节点主动错误                                       |")
    print("         1 发送节点被动错误                                       |")
    print("XTD      0 11位标准ID                                             |")
    print("         1 29位扩展ID                                             |")
    print("RTR      0 接收到的是数据帧                                       |")
    print("         1 接收到的是遥控帧                                       |")
    print("ID[28:0] 根据XTD，这里记录的11位或者29位ID                        |")
    print("MM[7:0]  消息标记                                                 |")
    print("ET[1:0]  00 保留                                                  |")
    print("         01 Tx event                                              |")
    print("         10 传输，尽管取消了                                      |")
    print("         11 保留                                                  |")
    print("EDL      0 标准帧                                                 |")
    print("         1 CANFD帧                                                |")
    print("BRS      0 发送帧可变波特率                                       |")
    print("         1 发送帧不可变波特率                                     |")
    print("DLC[3:0] 数据长度                                                 |")
    print("TXTS[15:0]发送时间戳                                              |")

	print(sA)
	print(string.format("|0x%-9x| 专用Tx buffer    | 字节范围(0-576)*4                |", FDCAN1_TxBufferSA))
	print(string.format("|           | 元素个数:%-8d| 元素范围0-32                     |", FDCAN1_TxBufferSANbr))
	print(string.format("|0x%-9x| TxFIFO/Txqueue   | 元素范围0-32                     |", FDCAN1_TxFIFOQueueSA))
	print(string.format("|           | 元素个数:%-8d|                                  |", FDCAN1_TxFIFOQueueNbr))
	print(string.format("|           | 模式:%-12s|                                  |", TxBufferMode[FDCAN1_TxFIFOQueueMode+1]))
	print(string.format("|           | 数据域字节数:%-4d|                                  |",CanDataSize[FDCAN1_TxBufferFieldSize+1]))
	print(string.format("|           | 未使用元素:%-6d|                                  |",  FDCAN1_TxFIFOTFFL))
	print(string.format("|           | 当前读取索引:%-4d|                                  |",FDCAN1_TxFIFOTFGI))
	print(string.format("|           | 当前写入索引:%-4d|                                  |",FDCAN1_TxFIFOTFQPI))
	print(string.format("|           | 缓冲状态:%-8s|                                  |",TxEventFIFOStatus1[FDCAN1_TxFIFOTFQF+1]))
	
	print(sB)
	print("31              24| 23                    16|15        8|7       0|")
	print(sB)
	print("ESI |XTD|RTP|           ID[28:0]                                  |")
	print(sB)
	print("MM[7:0]           |EFC|Res.|FDF|BPS|DLC[3:0]|  Reserved           |")


	print(sB)
    print("ESI      0 CAN FD格式中的ESI位仅取决于错误被动标志                |")
    print("         1 CAN FD格式中的ESI位传输为隐性                          |")
    print("XTD      0 11位标准ID                                             |")
    print("         1 29位扩展ID                                             |")
    print("RTR      0 接收到的是数据帧                                       |")
    print("         1 接收到的是遥控帧                                       |")
    print("ID[28:0] 根据XTD，这里记录的11位或者29位ID                        |")
    print("MM[7:0]  标记                                                 |")
    print("EFC      0 不存储Tx events                                        |")
    print("         1 存储Tx events                                          |")
    print("FDF      0 标准帧                                                 |")
    print("         1 CANFD帧                                                |")
    print("BRS      0 接收帧可变波特率                                       |")
    print("         1 接收帧不可变波特率                                     |")
    print("DLC[3:0] 数据长度                                                 |")

	print(sA)
	print(string.format("|0x%-9x| Trigger memory   | 字节范围(0-128)*4                |",FDCAN1_TriggerMemorySA))
	print(string.format("|           | 元素个数:%-8d| 元素范围0-64                     |",FDCAN1_TriggerMemorySANbr))
	print(sB)
end

--时间特性
function CANFD_ErrorStatus()
	local readvalue

	print("ECR错误计数器")
	print(sB)
	print("31              24| 23             16|15 |14          8|7       0 |")
	print(sB)
	print("      Res         |   CEL[7:0]       |RP | REC[6:0]    |TEC[7:0]  |")
	print(sB)
	readvalue = pg_read32(FDCAN1_ECR)
	print(string.format("      Res         |%-18d|%-3d|%-13d|%-10d|", 
	      (readvalue & 0x00FF0000)>>16, (readvalue & 0x00008000)>>15 , (readvalue & 0x00007F00)>>8, readvalue & 0x000000FF))
    print("-------------------------------------------------------------------")
    print("CEL[7:0]:每次发送错位计数或者接收错位计数，此值+1，读此bit可以复位|")
    print("        数值，计数到0xFF将停止计数。下次TEC，REC数值增加将设置中断|")
    print("         标志FDCAN_IR.ELO                                         |")
    print("RP      :0 接收错位计数器小于主动错位阈值128                      |")
    print("         1 接收错位计数器达到主动错位阈值128                      |")
    print("REC[6:0]:接收错位计数器，范围0 - 127                              |")
    print("TEC[7:0]:发送错位计数器，范围0 - 255,当使能了限制操作模式，检测到 |")
    print("         CAN协议错误时，TEC和REC停止增加，但CEL继续增加。         |")

	print(sA)
	print("PSR协议状态寄存器                                                 |")
	print(sB)
	print("22     16|15|14 |13  |12  |11  |10      8|7 |6 |5 |4    3|2     0 |")
	print(sB)
	print("TDCV[6:0]|  |PXE|REDL|RBRS|RESI|DLEC[2:0]|BO|EW|EP|ACT1:0|LEC[2:0]|")

	readvalue = pg_read32(FDCAN1_PSR)
	print(sB)
	print(string.format("%-9d|  |%-3d|%-4d|%-4d|%-4d|%-9d|%-2d|%-2d|%-2d|%-6d|%-8d|", 
	      (readvalue & 0x007F0000)>>16, (readvalue & 0x00004000)>>14, (readvalue & 0x00002000)>>13, (readvalue & 0x00001000)>>12,
		  (readvalue & 0x00000800)>>11, (readvalue & 0x00000700)>>8, (readvalue & 0x00000080)>>7, (readvalue & 0x00000040)>>6,
		  (readvalue & 0x00000020)>>5, (readvalue & 0x00000018)>>3, readvalue & 0x00000007))

    print(sB)
    print("TDCV[6:0]:发送延迟补偿值                                          |")
    print("PXE      : 0 上次读取访问后，没有协议异常事件                     |")
    print("           1 发生协议异常事件                                     |")
    print("REDL     : 接收CANFD消息,访问类型RX,读取复位                      |")
    print("           0 没有收到CANFD消息，这个bit是由CPU清零                |")
    print("           1 收到的CANFD帧里面EDL位被设置                         |")
    print("RBRS     : 最后收到的CANFD帧BRS位标志，访问类型RX,读取复位        |")
    print("           0 最后收到的FDCAN帧BRS位没有置1                        |")
    print("           1 最后收到的FDCAN帧BRS位置1                            |")
    print("RESI     : 最后收到的CANFD帧ESI位标志，访问类型RX,读取复位        |")
    print("           0 最后收到的FDCAN帧ESI位没有置1                        |")
    print("           1 最后收到的FDCAN帧ESI位置1                            |")
    print("DLEC[2:0]: 典型last err发生在FDCAN帧BRS位被设置的数据通信阶段。   |")
    print("           作用和LEC一样，当BRS位被设置的CANFD帧没有错误的收发后，|")
    print("           此bit将被清零                                          |")
    print("BO       : Bus_Off状态                                            |")
    print("           0 没有离线                                             |")
    print("           1 已经离线                                             |")

    print("EW       : 警告状态                                               |")
    print("           0 所有的错误计数器小于警告阈值96                       |")
    print("           1 其中一种错误计数器数值达到阈值96                     |")
    print("EP       : 主动错误                                               |")
    print("           0 CANFD处于主动错误状态，当检测到错误后，通常会参与总线|")
    print("             通信并发送主动错误标志。                             |")
    print("           1 CANFD处于被动错误状态                                |")
    print("ACT[1:0] : 监测节点的通信状态                                     |")
    print("           00 节点同步                                            |")
    print("           01 节点空闲                                            |")
    print("           10 节点作为接收器                                      |")
    print("           11 节点作为发送器                                      |")
    print("LEC[2:0] : 用来指示CAN总线上最后的错误类型，当收发正常后，此bit将 |")
    print("           被清0                                                  |")
    print("           000 无错误                                             |")
    print("           001 填充错误，一个序列的一部分出现了超过 5 个相同的位  |")
    print("           010 格式错误，接收帧的固定格式部分格式错误             |")
    print("           011 应答错误，发送消息后，未收到应答                   |")
    print("           100 Bit1Error，在消息传输期间（仲裁除外字段），设备想要|")
    print("               发送一个隐性电平（逻辑值为 1 的位），但是监控总线值|")
    print("               占主导地位                                         |")
    print("           101 Bit0Error，在消息传输期间（或确认位，或主动错误标志|")
    print("               ，或过载标志），设备想要发送显性电平（数据或标识符 |")
    print("               位逻辑值0)，但监控的总线值是隐性的                 |")
    print("           110 CRCError：收到消息的CRC校验和不正确。              |")
    print("           111 NoChange: 对协议状态寄存器的任何读取访问都会将LEC  | ")
    print("               重新初始化为7                                      |")
	print(sB)
end




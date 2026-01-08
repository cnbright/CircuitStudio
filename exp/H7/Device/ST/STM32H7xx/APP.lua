--以下快捷方式将显示在PC软件界面-------------
--F01=CANFD1初始化,CANFD_VarInit(FDCAN1_BASE)
--F02=CANFD2初始化,CANFD_VarInit(FDCAN2_BASE)
--F03=CANFD工作模式,CANFD_Mode()
--F04=CANFD波特率,CANFD_Bitrate()
--F05=CANFD过滤器,CANFD_Filter()
--F06=CANFD接收RxBufferFIFO,CANFD_Receive()
--F07=CANFD发送TxEventFIFO,CANFD_Transmit()
--F08=CANFD错误状态,CANFD_ErrorStatus()

dofile("0:/H7-TOOL/Lua/Device/ST/STM32H7xx/CANFD.lua")
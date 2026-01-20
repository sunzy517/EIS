#!/mnt/flash/ioc/x

dbLoadDatabase("/mnt/flash/ioc/x.dbd",0,0)
x_registerRecordDeviceDriver(pdbbase) 


xportInit()


EvoConfigure(1, 2)
#EvoConfigure(1, 1)
#EvoConfigure(1, 0)


dbLoadRecords("/mnt/flash/ioc/evoevg.db", "SUB=EVG, CARD=1")
dbLoadRecords("/mnt/flash/ioc/evgevent.db","SUB=EVG, CARD=1, NUM=1, ENM=1, DLY=0, MODE=FIX, CTRL=AUTO")
#dbLoadRecords("/mnt/flash/ioc/evgevent.db","SUB=EVG, CARD=1, NUM=2, ENM=2, DLY=10 MODE=FIX, CTRL=AUTO")
#dbLoadRecords("/mnt/flash/ioc/evgevent.db","SUB=EVG, CARD=1, NUM=3, ENM=3, DLY=20, MODE=FIX, CTRL=AUTO")



iocInit()

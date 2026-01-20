import json
from epics import PV
import time

pv_channels = {
            'energy': PV('energy'),
            'dose': PV('dose'),
            'totalnumshoot':PV('totalnumshoot'),
            'totalnumspots':PV('totalnumspots'),
            'numshoot':PV('numshoot'),
            # 'EVG:SQMevt1.DELY':PV('EVG:SQMevt1_DELY'),
            # 'EVG:SQMevt2.DELY':PV('EVG:SQMevt2_DELY'),
            'EVG:SQMevt3.ENM':PV('EVG:SQMevt3_ENM'),
            'EVG:SQMevt4.ENM':PV('EVG:SQMevt4_ENM'),
            'EVG.UPDATE':PV('EVG_UPDATE'),
            'open_shutter':PV("clapat:Shot_Mshutter_OPEN"),
            'close_shutter':PV("clapat:Shot_Mshutter_CLOSE"),
            "shutter_state":PV("clapat:Shot_Mshutter_STATE")
            }
# PV('EVG:SQMevt1_DELY').put(15)
# pv_channels["shutter_state"].put(0)
time.sleep(0.3)
# print(PV('EVG:SQMevt1.DELY').get())
# print(PV('EVG:SQMevt1_DELY').get())
# print(f"EVG:SQMevt1.DELY: {pv_channels['EVG:SQMevt1.DELY'].get()}")
# print(f"EVG:SQMevt2.DELY: {pv_channels['EVG:SQMevt2.DELY'].get()}")
print(f"EVG:SQMevt3.ENM: {pv_channels['EVG:SQMevt3.ENM'].get()}")
print(f"EVG:SQMevt3.ENM: {pv_channels['EVG:SQMevt4.ENM'].get()}")
print(f"open: {pv_channels['open_shutter'].get()}")
print(f"state: {pv_channels['shutter_state'].get()}")
print(f"EVG.UPDATE: {pv_channels['EVG.UPDATE'].get()}")

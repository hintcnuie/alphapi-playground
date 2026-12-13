import hal
import os

def boot_key_detect():
    k = hal.key_map.keys()
    for i in k:
        if hal.key_map[i].value()==0:
            return;
    import factory_reset
    
class CustomException(Exception):
    def __init__(self, message):
        super().__init__(message)

if 'testok' not in os.listdir():
    raise CustomException("No testok file exists.")
else:
    boot_key_detect()


import gc
gc.collect()
import variable
import time
import math
import basic
from basic import DataStruct
from basic import wait_time
import ubinascii
gc.collect()
import controlBoard
from controlBoard import Update
gc.collect()

import actuator
gc.collect()
import sensor
gc.collect()


def Loop1():
    actuator.InitNP(DataStruct('5'))
    while True:
        if (((DataStruct(sensor.read_infrared_sensor(DataStruct('4')))) == (DataStruct('1')))).BoolValue():
            play_loop = controlBoard.showString(DataStruct('You are'))
            play_loop_has_next = True
            while (play_loop_has_next):
                play_loop_has_next = next(play_loop)
                yield True
            play_loop = controlBoard.showString(DataStruct('Welcome'))
            play_loop_has_next = True
            while (play_loop_has_next):
                play_loop_has_next = next(play_loop)
                yield True
            play_loop = controlBoard.playUntilDone(DataStruct('r1.dat'))
            play_loop_has_next = True
            while (play_loop_has_next):
                play_loop_has_next = next(play_loop)
                yield True
            actuator.setPixelColor((DataStruct('1'))-1, DataStruct(16777215))
            actuator.setPixelColor((DataStruct('1'))-1, DataStruct(16777215))
            actuator.setPixelColor((DataStruct('1'))-1, DataStruct(16777215))
            actuator.setPixelColor((DataStruct('1'))-1, DataStruct(16777215))
        actuator.ShowRainbow()
        yield True
    yield False


loop1 = Loop1()
loop1HasNext = True


def Loop2():
    controlBoard.recAsync(DataStruct('r3.dat'))
    yield False


def Loop2Trigger(first):
    while True:
        if first:
            while controlBoard.getStatus(DataStruct('2')):
                yield True
        while not controlBoard.getStatus(DataStruct('2')):
            yield True
        break
    yield False


loop2 = None
loop2HasNext = False
loop2Trigger = Loop2Trigger(False)
loop2TriggerHasNext = True


def Loop3():
    play_loop = controlBoard.playUntilDone(DataStruct('r3.dat'))
    play_loop_has_next = True
    while (play_loop_has_next):
        play_loop_has_next = next(play_loop)
        yield True
    yield False


def Loop3Trigger(first):
    while True:
        if first:
            while controlBoard.getStatus(DataStruct('1')):
                yield True
        while not controlBoard.getStatus(DataStruct('1')):
            yield True
        break
    yield False


loop3 = None
loop3HasNext = False
loop3Trigger = Loop3Trigger(False)
loop3TriggerHasNext = True


def start():
    soundLoop = controlBoard.play_record_loop()
    loop1 = Loop1()
    loop1HasNext = True
    loop2 = None
    loop2HasNext = False
    loop2Trigger = Loop2Trigger(False)
    loop2TriggerHasNext = True
    loop3 = None
    loop3HasNext = False
    loop3Trigger = Loop3Trigger(False)
    loop3TriggerHasNext = True
    while True:
        Update()
        next(soundLoop)
        actuator.Update()
        sensor.Update()
        if loop1HasNext:
            loop1HasNext = next(loop1)
        if loop2TriggerHasNext:
            loop2TriggerHasNext = next(loop2Trigger)
            if loop2TriggerHasNext is False and loop2HasNext is False:
                loop2 = Loop2()
                loop2HasNext = True
        if loop2HasNext:
            loop2HasNext = next(loop2)
            if loop2TriggerHasNext is False and loop2HasNext is False:
                loop2Trigger = Loop2Trigger(True)
                loop2TriggerHasNext = True
        if loop3TriggerHasNext:
            loop3TriggerHasNext = next(loop3Trigger)
            if loop3TriggerHasNext is False and loop3HasNext is False:
                loop3 = Loop3()
                loop3HasNext = True
        if loop3HasNext:
            loop3HasNext = next(loop3)
            if loop3TriggerHasNext is False and loop3HasNext is False:
                loop3Trigger = Loop3Trigger(True)
                loop3TriggerHasNext = True


def version():
    return '62299fbd5223437c8f57ba06b5379cb6'


gc.collect()


import os
import pygame as pg
from random import shuffle

pg.mixer.init()

class Sounds():
    def __init__(self):

        self.sound_dict = {}
        self.master_vol = 1
        self.sfx_vol = 1
        self.music_vol = 1

        for sound in os.listdir("sounds/"):
            print(sound)
            if sound.endswith(".ogg"):
                self.sound_dict[sound] = pg.mixer.Sound("sounds/"+sound)

    def play_sound(self, id, volume=1, loops=0, type="sfx"):

        if (id) in self.sound_dict.keys():
            if type == "sfx":
                volume *= self.sfx_vol
            elif type == "music":
                volume *= self.sfx_vol
            volume *= self.master_vol

            self.sound_dict[id].set_volume(volume)
            self.sound_dict[id].play(loops)

    def play_sound_shuffle(self, id_list, volume=1, loops=0, type="sfx"):
        shuffle(id_list)
        self.play_sound(id_list[0],volume,loops,type)
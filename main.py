#The main file where everything is run

import pygame as pg
import configparser, json
import timer as t
import sprites as s
import grid as g
import sounds as sou
import figure, easing, ui, asyncio

V = pg.Vector2
V3 = pg.Vector3



class Window:
    """Class that manages window resizing, scale and clock dt"""

    def __init__(self) -> None:
        
        #Dimensions of the window and game. Game dimensions will be
        #scaled to fit into the center of the window and will be the
        #size of the game in pixels
        self.window_dims = V(640*2,360*2)
        self.fullscreen_dims = pg.display.list_modes()[0]
        self.game_dims = V(640,360)

        #Variables to help with scaling
        self.scale = None
        self.game_rect = None

        #Variables used to access the display surface and it's state
        self.window = pg.display.set_mode(self.window_dims)
        self.mode = None

        self.background = pg.Surface(self.window_dims)
        self.foreground = pg.Surface(self.window_dims)

        #Variables about the clock and the games FPS
        self.fps = 65
        self.clock = pg.time.Clock()
        self.dt = None

        #Update scale to newly sized window
        self.update_scale()

        #Set mode to windowed mode
        self.windowed()

        #Get first delta time from clock to avoid any zero division
        self.update()
    
    def update_scale(self):
        """
        Updates the scale and game_rect attributes based on the size
        of the window, use after changing the size of the display
        """

        #Get current dimensions of display surface
        window_surf_size = self.window.get_size()

        #Calculate int scale to fit game dimensions into window dimensions
        self.scale = min(window_surf_size[0]//self.game_dims[0],
                         window_surf_size[1]//self.game_dims[1])
        
        #Create new game rect using new scale and center it
        self.game_rect = pg.Rect(V(0),self.game_dims * self.scale)
        self.game_rect.center = self.window.get_rect().center
    
    def scale_rect(self,rect,in_game_rect=True):
        """
        Scales a rect using scale attribute,
        If in_game_rect is true offsets it using game_rect attribute

        Parameters:
        rect(pg.Rect): Rect to be resized
        in_game_rect(bool): If rect should be offset by game dimensions

        Returns
        pg.Rect: Scaled Rect
        """
        topleft = V(rect.topleft)

        rect = rect.scale_by(self.scale)
        
        rect.topleft = topleft * self.scale

        if in_game_rect:
            rect.topleft = (rect.topleft + 
                            V(self.game_rect.topleft))

        return rect
    
    def windowed(self):
        """Sets the display to a resizeable window"""

        #Modify pygame display to enable resizeable windowed mode
        self.window = pg.display.set_mode(self.window_dims,pg.RESIZABLE)
        self.mode = "windowed"

        #Update scale as window dimensions might have changed
        self.update_scale()
    
    def fullscreen(self):
        """Sets the display to fullscreen"""

        #Modify pygame display to enable fullscreen mode
        self.window = pg.display.set_mode(self.fullscreen_dims,
                                          pg.FULLSCREEN)
        self.mode = "fullscreen"

        #Update scale as window dimensions might have changed
        self.update_scale()

    def blit(self,surf:pg.Surface,dest:pg.Rect,offset=V(0,0),scale_rect=True,special_flags=0,behind=False):
        """
        Shorthand for drawing to the window, also scaled to draw to
        the window

        Parameters:
            surf (pg.Surface): The surface to be drawn
            dest (pg.Rect): The rect position for the surface to be drawn
            to, this will be used to scale the surface to the window scale
            offset (pg.Vector2): The offset from the scaled game screen
            scale_rect(bool): If the dest rect will be scaled
            special_flags(pygame flags): special flags used in pg blits

        """

        dest.topleft = V(dest.topleft) + (offset*self.scale)

        #Scale the surface and rect based on scale_rect
        if scale_rect:
            surf = pg.transform.scale_by(surf,self.scale)
            dest = self.scale_rect(dest)


        #Draw surface to window
        if behind:
            self.background.blit(surf,dest.topleft,None,special_flags)
        else:
            self.foreground.blit(surf,dest.topleft,None,special_flags)
           
    def blit_precise(self,surf:pg.Surface,topleft:V,size:V,behind=False):
        """draw scaled image precisely, as scaled rects are int only"""

        topleft *= self.scale
        topleft += self.game_rect.topleft

        size *= self.scale

        surf = pg.transform.scale_by(surf,self.scale)
        rect = pg.Rect(topleft,size)

        if behind:
            self.background.blit(surf,rect)
        else:
            self.foreground.blit(surf,rect)

    def fill_corners(self):
        # Fill in corners of game window
        top_dims = V(self.window.get_width(),
                     (self.window.get_height()-self.game_rect.height)/2)
        
        side_dims = V((self.window.get_width()-self.game_rect.width)/2,
                      self.window.get_height())
        
        self.window.fill(V3(0,0,0),pg.Rect((0,0),side_dims))
        self.window.fill(V3(0,0,0),pg.Rect((0,0),top_dims))

        self.window.fill(V3(0,0,0),pg.Rect((self.window.get_width()-side_dims[0],0)
                                           ,side_dims))
        self.window.fill(V3(0,0,0),pg.Rect((0,self.window.get_height()-top_dims[1])
                                           ,top_dims))
    
    def update(self):
        """Updates dt and flips display as well as filling the background"""

        self.dt = self.clock.tick(self.fps)/1000
        if self.dt > 1:
            self.dt = 1/60

        self.window.blit(self.background,(0,0))

        self.window.blit(self.foreground,(0,0))

        self.fill_corners()

        pg.display.flip()

        self.window.fill(V3(0,0,0))
        self.window.fill(V3(0,0,80),self.game_rect)

        self.background = pg.Surface(self.window.get_rect().size).convert_alpha()
        self.background.fill((0,0,0,0))

        self.foreground = pg.Surface(self.window.get_rect().size).convert_alpha()
        self.foreground.fill((0,0,0,0))

class Events:
    """Class that manages key inputs and key names"""

    def __init__(self) -> None:

        #Variables to store key states
        self.held_keys = []
        self.held_keys_time = {}
        self.pressed_keys = []
        self.ctrl_set = 0

        #Key map id assignments, one key map id can have multiple keys,
        #key names are at https://www.pygame.org/docs/ref/key.html
        self.key_map = {"up":["w","up"],
                        "down":["s","down"],
                        "left":["a","left"],
                        "right":["d","right"],
                        "enter":["return"],
                        "rotate_clock":["w","up"],
                        "rotate_anti_clock":["j",
                                             "z"
                                             "left ctrl"],
                        "hard_drop":["space"],
                        "hold_block":["k",
                                      "x",
                                      "right shift"],
                        "pause":["escape"]}

        self.mouse_down = False
        self.mouse_up = False
        self.mouse_focus = False
    
    def update(self,dt):
        """
        Reads pygame events to get pressed/held keys

        Parameters:
        dt (float): delta time in seconds, obtained from window class
        """

        # Reset pressed keys every frame, pressed keys are active for
        #only one frame
        self.pressed_keys = []
        self.mouse_down = False
        self.mouse_up = False

        # Loop through pygame events
        for event in pg.event.get():
            
            # Allow exit when the x button is pressed on the window
            if event.type == pg.QUIT:
                exit()

            # Event for when any key if pressed
            if event.type == pg.KEYDOWN:

                # Get key name
                key = pg.key.name(event.key)

                # Add key name to held_keys if it isn't there
                # Add time to record how long key is pressed
                if key not in self.held_keys:
                    self.held_keys.append(key)
                    self.held_keys_time[key] = dt
                else:
                    self.held_keys_time[key] += dt
                
                # Add key name to pressed_keys
                self.pressed_keys.append(key)

            # Event for when any key is let go
            if event.type == pg.KEYUP:

                # Get key name
                key = pg.key.name(event.key)

                # Remove key name if it is in held_keys
                if key in self.held_keys:
                    self.held_keys.remove(key)
                    del self.held_keys_time[key]
            
            if event.type == pg.MOUSEBUTTONDOWN:
                self.mouse_down = True

            if event.type == pg.MOUSEBUTTONUP:
                self.mouse_up = True
            
            if event.type == pg.VIDEORESIZE and window.mode == "windowed":
                window.update_scale()
        

        rel_movement = pg.mouse.get_rel()

        if rel_movement != (0,0):
            self.mouse_focus = True
            pg.mouse.set_visible(True)
        elif rel_movement == (0,0) and self.pressed_keys != []:
            self.mouse_focus = False
            pg.mouse.set_visible(False)

    def key_held(self,key_map_id):
        """
        Check if keys in keymap are held based on id
        
        Parameters:
        key_map_id (str): The name given to an input in self.key_map

        Returns:
        bool: Returns True if key is held
        """

        key_held = False

        # Multiple keys can be in one key map id, check held keys for
        # each key in given key map id
        for i,key in enumerate(self.key_map[key_map_id]):
            if key in self.held_keys:
                key_held = True
        
        return key_held
    
    def key_pressed(self,key_map_id):
        """
        Check if keys in keymap are pressed based on id
        
        Parameters:
        key_map_id (str): The name given to an input in self.key_map

        Returns:
        bool: Returns True if key is held
        """

        key_pressed = False

        # Multiple keys can be in one key map id, check pressed keys for
        # each key in given key map id
        for i,key in enumerate(self.key_map[key_map_id]):

            if key in self.pressed_keys:
                if len(self.key_map[key_map_id]) > 1:
                    self.ctrl_set = min(1,i)
                key_pressed = True
        
        return key_pressed

    def get_key_assigned(self,key_map_id):
        options = self.key_map[key_map_id]
        if len(options) == 1:
            return options[0]
        else:
            return options[self.ctrl_set]

    def get_mouse_pos(self,window,scaled=True):
        pos = V(pg.mouse.get_pos())
        if scaled:
            pos = pos - V(window.game_rect.topleft)
            pos = pos / window.scale
        return pos

class Preferences:
    def __init__(self) -> None:
        self.file_name = "user_data/preferences.cfg"
        self.config = configparser.ConfigParser()
        self.preferences = {}

        # Functions used to cast types when loading from cfg file
        self.preferences_types = {
            "resolution":self.parse_double,
            "fullscreen":bool,
            "master_vol":int,
            "music_vol":int,
            "fx_vol":int
            }

        self.start()
    
    def start(self):
        self.read()

    def parse_double(self,string):
        """Parses a list/tuple of two integers"""
        split_up = string.strip("()[]").split(", ")
        map(lambda x : int(x),split_up)

        return split_up
    
    def parse_string_list(self,string):
        return string.strip("()[]").split(", ")

    def defaults(self):
        """Set preferences to default values"""
        self.preferences = {
            "resolution":list[pg.display.list_modes()[0]],
            "fullscreen":True,
            "master_vol":70,
            "music_vol":100,
            "fx_vol":100
            }

    def read(self):
        """Loads preferences from preferences.cfg"""

        # Check file exists/is valid
        try:
            self.config.read(self.file_name)
            self.preferences = dict(self.config["Preferences"])
            print(self.preferences)
            for (k,v) in self.preferences.items():
                type_cast = self.preferences_types[k]
                self.preferences[k] = type_cast(v)
        except Exception as error:
            print("Invalid/Missing preferences file, writing defaults")
            print(error)
            self.defaults()
            self.write()
        

    def write(self):
        """Writes current preferences to preferences.cfg"""
        format_preferences = dict(self.preferences)
        for (k,v) in format_preferences.items():
            format_preferences[k] = str(v)
        
        self.config.read(self.file_name)
        self.config["Preferences"] = format_preferences
        with open(self.file_name,"w") as config_file:
            self.config.write(config_file)
        config_file.close()

class Keybinds(Preferences):
    def __init__(self) -> None:
        super().__init__()
        self.file_name = "user_data/preferences.cfg"
    
    def start(self):
        pass

class Scenes:
    def __init__(self) -> None:
        self.scenes = {"main_menu":self.main_menu,
                       "game":self.game,
                       "options":self.options,
                       "game_over":self.game_over
                       }
        self.current_scene = "main_menu"

        self.grid = g.Grid(window,styles)

        self.menu_buttons = ui.Button_List({"play":"play",
                                            "options":"options",
                                            "credits":"credits",
                                            },
                                           pg.Rect(0,0,180,100),
                                           5)
        self.menu_buttons.center_to(window.game_dims/2,V(0,40))
        self.menu_buttons.set_greyed("credits",True)
        self.option_buttons = ui.Button_List({"resolution":"resolution",
                                              "fullscreen":"fullscreen",
                                              "master":"master volume",
                                              "music":"music volume",
                                              "fx":"fx volume",
                                              "keybinds":"change keybinds",
                                              "apply":"apply changes",
                                              "back":"resume",
                                              "reset":"restart",
                                              "main_menu":"main menu"},
                                              pg.Rect(0,0,180,100),5)
        self.option_buttons.center_to(window.game_dims/2)
        self.option_buttons.set_option_btn("resolution",
                                           pg.display.list_modes())
        self.option_buttons.set_option_btn("fullscreen",
                                           [True,False])
        self.option_buttons.set_option_btn("master",
                                           list(range(0,101,10)))
        self.option_buttons.set_option_btn("music",
                                           list(range(0,101,10)))
        self.option_buttons.set_option_btn("fx",
                                           list(range(0,101,10)))
        self.option_buttons.set_greyed("keybinds",True)
        self.option_buttons.set_greyed("back",True)
        self.option_buttons.set_greyed("main_menu",False)
        self.option_buttons.set_greyed("reset",True)

        self.in_game = False

        self.game_over_buttons = ui.Button_List({"retry":"try again",
                                                "main_menu":"main menu"},
                                                pg.Rect(0,0,180,100),5)
        self.game_over_buttons.center_to(window.game_dims/2)

        self.snapshot_surf = pg.Surface((1,1))
        self.snapshot_offset = V(-200,0)
        self.snapshot_timer = 0
        self.snapshot_timer_max = 1.5

    def game(self,dt:float,window:Window,styles:s.Styles,events:Events,sprites:s.Sprites,fonts:s.Fonts,sounds):
        self.in_game = True
        self.grid.update(dt,window,styles,events,sprites,fonts,sounds)

        if self.grid.game_over:
            self.take_snapshot(window)
            self.grid.score.resolve_pending()
            self.current_scene = "game_over"

        elif events.key_pressed("pause"):
            self.option_buttons.set_greyed("back",False)
            self.option_buttons.set_greyed("main_menu",False)
            self.current_scene = "options"
            self.take_snapshot(window)

    def main_menu(self,dt:float,window:Window,styles:s.Styles,events:Events,sprites:s.Sprites,fonts:s.Fonts,sounds):
        self.in_game = False
        # draw/update buttons
        self.menu_buttons.update(dt,window,fonts,events,sounds)

        # draw logo
        logo_surf = sprites.get_sprite("sprites/logo.png","logo")
        logo_rect = logo_surf.get_rect()
        logo_rect.centerx = window.game_dims[0]//2
        logo_rect.top = 30
        window.blit(logo_surf,logo_rect)

        # Events for pressing buttons and switching scenes
        match self.menu_buttons.get_pressed():
            case "play":
                self.grid.reset_game(window,styles)
                self.current_scene = "game"
                self.option_buttons.set_greyed("reset",False)
            case "options":
                self.option_buttons.set_greyed("back",True)
                self.option_buttons.set_greyed("main_menu",False)
                self.current_scene = "options"
                self.take_snapshot(window)
            case "quit":
                quit()
    
    def options(self,dt:float,window:Window,styles:s.Styles,events:Events,sprites:s.Sprites,fonts:s.Fonts,sounds):
        self.option_buttons.update(dt,window,fonts,events,sounds)
        self.draw_snapshot(dt,window)

        match self.option_buttons.get_pressed():
            case "back":
                if self.in_game:
                    self.current_scene = "game"
                else:
                    self.current_scene = "main_menu"
            case "keybinds":
                pass
                # self.current_scene = "keybinds"
            case "quit":
                quit()
            case "main_menu":
                self.current_scene = "main_menu"
                self.option_buttons.set_greyed("reset",True)
            case "reset":
                self.grid.reset_game(window,styles)
                self.current_scene = "game"

    def game_over(self,dt:float,window:Window,styles:s.Styles,events:Events,sprites:s.Sprites,fonts:s.Fonts,sounds):
        self.game_over_buttons.update(dt,window,fonts,events,sounds)
        self.draw_snapshot(dt,window)

        # Draw score
        score_rect = pg.Rect(0,0,50,fonts.char_dims[1])
        score_rect.center = window.game_dims//2
        score_rect.y = 70
        text = ["SCORE",str(self.grid.score.score),"LEVEL",str(self.grid.score.level)]

        for s in text:
            fonts.draw_font(s,score_rect,window,"oldschool",True)
            score_rect.y += fonts.char_dims[1]+3

        match self.game_over_buttons.get_pressed():
            case "main_menu":
                self.current_scene = "main_menu"
                self.in_game = False
            case "retry":
                self.grid.reset_game(window,styles)
                self.current_scene = "game"
            case "quit":
                quit()


    def update(self,dt:float,window:Window,styles:s.Styles,events:Events,sprites:s.Sprites,fonts:s.Fonts,sounds):
        self.scenes[self.current_scene](dt,window,styles,events,sprites,fonts,sounds)

    def take_snapshot(self,window:Window):
        # takes a still snapshot of the current foreground
        self.snapshot_surf = window.foreground.copy().convert_alpha()

        self.snapshot_timer = 0

    def draw_snapshot(self,dt:float,window:Window):
        self.snapshot_timer += dt

        t = easing.ease_out_cubic(min(self.snapshot_timer,self.snapshot_timer_max)/self.snapshot_timer_max)
        
        offset = easing.lerp(t,V(0,0),self.snapshot_offset)
        
        alpha = easing.lerp(t,200,50)
        self.snapshot_surf.set_alpha(alpha)
        
        window.blit(self.snapshot_surf,window.window.get_rect(),offset,False,0,True)

        


    

pg.init()

window = Window()
events = Events()
timer = t.Timers()
preferences = Preferences()

sprites = s.Sprites()
styles = s.Styles(sprites)
fonts = s.Fonts()
sounds = sou.Sounds()

scenes = Scenes()

# Main game loop
async def main():
    while True:
        window.update()
        events.update(window.dt)
        timer.update(window.dt)

        styles.draw_background(window.dt,window,sprites)
        scenes.update(window.dt,window,styles,events,sprites,fonts,sounds)

        await asyncio.sleep(0)

asyncio.run(main())

    
    




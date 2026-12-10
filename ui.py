import easing
import pygame as pg

V = pg.Vector2
V3 = pg.Vector3
class Button:
    def __init__(self,text:str,rect:pg.Rect,padding:pg.Vector2 = V(0,0)) -> None:
        self.text = text
        self.rect = rect
        self.draw_rect = self.rect.copy()
        self.padding = padding

        self.base_colour = pg.Color(0,0,0,0)
        self.hover_colour = pg.Color(150,150,150,100)
        self.pressed_colour = pg.Color(150,150,150,255)

        self.pressed = False
        self.activated = False

        self.focused = False
        self.focused_pressed = False
        self.focused_pressed_last = False
        self.focused_activated = False

        self.transition_time = 0
        self.transition_time_max = 0.25

        self.greyed = False

    def lerp_colour(self,t:float,colour1:pg.Color,colour2:pg.Color):
        # Lerp alpha and rgb of colour separately

        t = self.transition_time/self.transition_time_max
        alpha = easing.lerp(t,colour1.a,colour2.a)
        rgb_1 = V3(colour1.r,colour1.g,colour1.b)
        rgb_2 =  V3(colour2.r,colour2.g,colour2.b)
        rgb = easing.lerp(t,rgb_1,rgb_2)
        
        # Set arguments to int
        arguments = [*rgb,alpha]
        for i,v in enumerate(arguments):
            arguments[i] = int(v)

        return pg.Color(*arguments)

    def update(self,dt,window,fonts,events,sound):
        self.activated = False
        self.focused_activated = False
        current_colour = self.base_colour

        # Sound on initial hover
        if ((self.draw_rect.collidepoint(events.get_mouse_pos(window)) and
            events.mouse_focus) or self.focused) and self.transition_time == 0 and not self.greyed:
            sound.play_sound("click.ogg",0.2)
        
        # Button activation happens on key release rather than press
        # Mouse collision code if not grayed
        if self.greyed:
            pass
        elif (self.draw_rect.collidepoint(events.get_mouse_pos(window)) and
            events.mouse_focus):
            
            if events.mouse_down:
                self.pressed = True


            if events.mouse_up:
                self.pressed = False
                self.activated = True

            self.transition_time = min(self.transition_time_max,
                                       self.transition_time+dt)

            if self.pressed:
                t = self.transition_time/self.transition_time_max
                current_colour = self.lerp_colour(t,self.hover_colour,
                                                  self.pressed_colour)
            
            else:
                t = self.transition_time/self.transition_time_max                
                current_colour = self.lerp_colour(t,self.base_colour,
                                                  self.hover_colour)
        # Keyboard only code
        elif self.focused:
            # Play sound on initial focus
            

            self.transition_time = min(self.transition_time_max,
                                       self.transition_time+dt)
            
            t = self.transition_time/self.transition_time_max
            current_colour = self.lerp_colour(t,self.base_colour,self.hover_colour)

            current_colour = self.lerp_colour(t,self.base_colour,
                                              self.hover_colour)
        
            if self.focused_pressed:
                if not self.focused_pressed_last:
                    self.focused_pressed_last = True
                    

                self.transition_time = min(self.transition_time_max,
                                        self.transition_time+dt)

                t = self.transition_time/self.transition_time_max
                current_colour = self.lerp_colour(t,self.hover_colour,
                                                self.pressed_colour)
            elif not self.focused_pressed and self.focused_pressed_last:
                self.focused_activated = True
                self.focused_pressed_last = False

        # No animations/action if not focused/hovered
        else:
            self.transition_time = 0
            self.pressed = False
        
        
        self.pressed_response(dt,window,fonts,events)

        self.focused_pressed = False
        
        # Draw rect
        self.draw_rect = self.rect.copy()
        self.draw_rect.width += self.padding[0]*2
        self.draw_rect.height += self.padding[1]*2
        self.draw_rect.center = self.rect.center
        
        surf = pg.Surface(self.draw_rect.size).convert_alpha()
        surf.fill(current_colour)
        surf.set_alpha(current_colour.a)

        window.blit(surf,self.draw_rect)

        # Draw font
        if self.greyed:
            fonts.draw_font(self.text,self.rect,window,center=True,alpha=255//2)
        else:
            fonts.draw_font(self.text,self.rect,window,center=True)

        # Sound on activation
        if (self.activated or self.focused_activated):
            sound.play_sound("switch.ogg",0.5)

    # Functions used for keyboard only controls
    def focus(self):
        self.focused = True
    
    def unfocus(self):
        self.focused = False
    
    def hold(self):
        self.focused_pressed = True

    def get_pressed(self):
        if self.activated or self.focused_activated:
            return True
        return False

    # Blank function used for inheritance
    def pressed_response(self,dt,window,fonts,events):
        pass

    def set_greyed(self,greyed_type):
        self.greyed = greyed_type
    
    def __repr__(self) -> str:
        return f"Button({self.text},{self.rect})"

class OptionButton(Button):
    def __init__(self,text:str,option_list:list,rect:pg.Rect,
                 padding:pg.Vector2 = V(0,0)) -> None:
        
        super().__init__(text,rect,padding)
        self.option_list = option_list

        self.original_text = str(self.text)

        self.option_select = 0
    
    def pressed_response(self,dt,window,fonts,events):
        selected = self.option_list[self.option_select]
        self.text = f"{self.original_text}:{selected}"

        if self.get_pressed():
            self.next_option()

    def next_option(self):
        self.option_select = int((self.option_select+1)%len(self.option_list))
    
    def select_option(self,object):
        self.option_select = self.option_list.index(object)
       

class Button_List:
    def __init__(self,button_names:dict,rect:pg.Rect
                 ,gap:float = 0,padding=2)-> None:
        
        self.button_dict = {}
        self.button_order = []

        self.rect = rect
        self.pos = V(self.rect.topleft)
        self.gap = gap

        self.focused = None

        self.dir_held_timer = 0
        self.dir_held_max = 0.5
        self.dir_held_skip = 0.3

        for (name,text) in button_names.items():
            self.button_dict[name] = Button(text,
                                            pg.Rect(V(0,0),
                                                    V(self.rect.width,9)),
                                                    V(padding))
            self.button_order.append(name)

    def up(self):
        # try to get the next in the list
        next = max(0,self.focused-1)
        button = self.button_dict[list(self.button_dict.keys())[next]]

        # if the next in the list is greyed out, go to the one after that
        while button.greyed is True:

            prev = int(next)
            next = max(0,next-1)

            # if all of the next buttons are greyed out, keep the current button
            if prev == next:
                next = self.focused
                break

            button = self.button_dict[list(self.button_dict.keys())[next]]

        self.focused = next
        
    def down(self):
        # try to get the next in the list
        next = min(len(self.button_dict.keys())-1,self.focused+1)
        button = self.button_dict[list(self.button_dict.keys())[next]]

        # if the next in the list is greyed out, go to the one after that
        while button.greyed is True:

            prev = int(next)
            next = min(len(self.button_dict.keys())-1,next+1)

            # if all of the next buttons are greyed out, keep the current button
            if prev == next:
                next = self.focused
                break

            button = self.button_dict[list(self.button_dict.keys())[next]]

        self.focused = next

    def update(self,dt,window,fonts,events,sounds):

        # keyboard only controls
        if events.mouse_focus == False:
            
            if self.focused == None:
                self.focused = 0
            
            if events.key_pressed("up"):
                self.up()
                self.dir_held_timer = 0
            elif events.key_pressed("down"):
                self.down()
                self.dir_held_timer = 0
            
            # If direction is held for given time, keep going in that
            # direction instead of just once
            if events.key_held("up") or events.key_held("down"):
                self.dir_held_timer += dt

                if self.dir_held_timer > self.dir_held_max:
                    self.dir_held_timer = self.dir_held_skip
                    if events.key_held("up"):
                        self.up()
                    elif events.key_held("down"):
                        self.down()

        draw_pos = V(self.pos)    
        for (name,button) in self.button_dict.items():
            
            if not self.focused is None:
                focused_name = self.button_order[self.focused]
                if name == focused_name and not events.mouse_focus:
                    button.focused = True

                    if events.key_held("enter"):
                        button.focused_pressed = True

                else:
                    button.focused = False

            button.rect.topleft = V(draw_pos)
            button.update(dt,window,fonts,events,sounds)

            draw_pos += V(0,button.rect.height+(button.padding[1]*2)+self.gap)

    def set_option_btn(self,id,option_list,selected=None):
        base_btn = self.button_dict[id]
        self.button_dict[id] = OptionButton(base_btn.text,option_list,
                                            base_btn.rect,base_btn.padding)
        
        if not selected is None:
            self.button_dict[id].select_option(selected)
        
    
    def get_pressed(self):
        for (name,button) in self.button_dict.items():
            if button.get_pressed():
                return name

        return None
        
    def center_to(self,center_pos,offset=V(0,0)):
        self.rect.center = center_pos
        self.rect.center = V(self.rect.center) + offset
        self.pos = V(self.rect.topleft)
    
    def change_text(self,id,new_text):
        button = self.button_dict[id]
        if type(button) is OptionButton:
            button.original_text = new_text
        else:
            button.text = new_text

    def set_greyed(self,id,greyed_type):
        button = self.button_dict[id]
        button.set_greyed(greyed_type)

        


            
        
        
        


    

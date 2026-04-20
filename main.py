import pygame
import asyncio
import math
import random

async def main():      
    pygame.init()
    screen_width = 1400
    screen_height = 800
    screen = pygame.display.set_mode((screen_width, screen_height))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 50, bold = True)
    font2 = pygame.font.SysFont("Arial", 35, bold = True)
    font3 = pygame.font.SysFont("Arial", 20, bold = True)

    background = pygame.image.load("background.png").convert()
    background = pygame.transform.scale(background, (screen_width, screen_height))
    background.set_alpha(100)
    background_y = 0

    lava = pygame.image.load("lava.png").convert_alpha()
    lava = pygame.transform.scale(lava, (screen_width, 80))
    lava_x = 0
    lava_y = 0
    lava_speed = 1

    x_symbol = pygame.image.load("x_symbol.png").convert_alpha()
    x_symbol = pygame.transform.scale(x_symbol, (80, 80))

    sounds = {        
        "jump": [3, 0.1],
        "recharge": [3, 0.25],
        "fire": [3, 0.25],
        "shift": [1, 0.5],
        "fail": [1, 0.05],        
        "rule_break": [1, 0.25]        
    }

    score_cooldown = 60
    current_score_cooldown = score_cooldown
    spawn_cooldown = 10
    current_spawn_cooldown = spawn_cooldown
    rule_cooldown = 30
    current_rule_cooldown = None
    score = 0
    high_score = 0
    max_stamina = 150

    player1 = None
    player2 = None
    dying_tick = 0
    recharge_tick = 0
    dying = False
    controlling = None
    last_frame_shifted = False

    objects = []
    players = []
    rule = []
    keys = set()  

    def list_text(lines, font, color, x, y):
        for line in lines:
            text = font.render(line, True, color)
            screen.blit(text, (x - text.get_width() // 2, y - text.get_height() // 2))
            y += text.get_height() + 10

    def play_sound(sound_name):        
        sound = pygame.mixer.Sound(sound_name + "_" + str(random.randint(1, sounds[sound_name][0])) + ".ogg")
        sound.set_volume(sounds[sound_name][1])
        sound.play()

    def kill():
        nonlocal dying
        if not dying:
            dying = True            
            play_sound("fail")
            for player in players:
                player.vel_y = -24
    
    def generate_rule():
        rule.clear()
        i = random.randint(2, 4)
        while i > 0:            
            rule_item = random.choice(["move left", "move right", "jump", "touch yellow", "touch green", "touch purple", "touch orange", "touch cube"])
            if not len(rule) or rule[-1] != rule_item:
                i -= 1
                rule.append(rule_item)
    
    def check_with_rule(logged):
        nonlocal dying
        nonlocal current_rule_cooldown
        nonlocal rule_cooldown
        if len(rule) and rule[0] == logged and not dying and not current_rule_cooldown:
            current_rule_cooldown = rule_cooldown
            play_sound("rule_break")

    class obj:
        def __init__(self, x, y, width, height, color, is_player):
            self.rect = pygame.Rect(x - width / 2, y - height / 2, width, height)
            self.color = color            
            self.vel_x = 0
            self.vel_y = 0
            self.recharge_tick = 0
            self.dying_tick = 0      
            self.is_player = is_player            
            self.stamina = max_stamina
            self.on_ground = False 
            self.burnt = False            

        def jump(self):                        
            if self.on_ground and self.stamina > 0:
                play_sound("jump")
                self.vel_y = -20 * 1 + abs(1 - lava_speed) / 2
            check_with_rule("jump")

        def collision_check(self, axis):
            nonlocal dying
            nonlocal recharge_tick
            if self.is_player and not dying:                
                for other in objects:
                    if other != self and other.rect.y > -other.rect.height and self.rect.colliderect(other.rect):
                        if other.is_player:
                            if recharge_tick <= 0 and (self.stamina < max_stamina - 20 or other.stamina < max_stamina - 20):
                                recharge_tick = 15
                                self.stamina = max_stamina
                                other.stamina = max_stamina                                
                                play_sound("recharge")
                            check_with_rule("touch cube")
                        if axis == "x": 
                            if self.vel_x > 0:
                                self.rect.right = other.rect.left
                            if self.vel_x < 0: 
                                self.rect.left = other.rect.right
                        if axis == "y":
                            if self.vel_y + lava_speed > 0:
                                self.rect.bottom = other.rect.top
                                self.vel_y = 0
                                self.on_ground = True
                                if controlling == self and not other.is_player:
                                    check_with_rule("touch " + other.color)
                            elif self.vel_y < 0: 
                                self.rect.top = other.rect.bottom
                                self.vel_y = 0
                    if self.rect.x < 0:
                        self.rect.x = 0
                    elif self.rect.x + self.rect.width > screen_width:
                        self.rect.x = screen_width - self.rect.width
        
        def render(self):
            nonlocal recharge_tick
            nonlocal dying_tick
            color = self.color
            if self.is_player:
                if dying:
                    if controlling == self:
                        dying_tick -= 1
                    if dying_tick <= 0:
                        self.dying_tick = 20
                    if dying_tick > 10:
                        color = "black"
                elif recharge_tick > 0:
                    if controlling == self:
                        recharge_tick -= 1
                    color = "green"

                if self.stamina <= 0:
                    self.stamina = 0
                    self.vel_x = 0
                if self.vel_x != 0:
                    self.stamina -= 1

            self.rect.y += lava_speed
            if self.rect.y > screen_height + 100:
                if self in objects:
                    objects.remove(self)
                    if self in players:
                        players.remove(self)
                    return
                
            if not self.burnt and self.rect.y > lava_y:
                self.burnt = True
                play_sound("fire")
                if self.is_player:
                    kill()
            
            if dying:
                self.rect.x += random.randint(-5, 5)

            if dying or self.is_player:
                self.rect.x += self.vel_x 
                self.collision_check("x")
                self.vel_y += 0.8
                self.rect.y += self.vel_y
                self.on_ground = False
                self.collision_check("y")            

            pygame.draw.rect(screen, color, self.rect)
            if self.is_player:
                text_color = "green"
                percent = int((self.stamina / max_stamina) * 100)
                if percent == 0:
                    text_color = "black"
                elif percent < 20:    
                    text_color = "orange"
                elif percent < 50:
                    text_color = "yellow"
                text = font3.render(str(percent), True, text_color)
                text_rect = text.get_rect(center = self.rect.center)
                screen.blit(text, text_rect)

            outline_color = "black"
            if controlling == self:
                outline_color = "yellow"
            pygame.draw.rect(screen, outline_color, self.rect, 3)
    
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return           

            if event.type == pygame.KEYDOWN:
                keys.add(event.key)

            elif event.type == pygame.KEYUP:
                if event.key in keys:
                    keys.remove(event.key)           
        
        screen.fill((7, 193, 245))            
        if background_y >= screen_height:
            background_y = 0 
        screen.blit(background, (0, background_y))
        screen.blit(background, (0, background_y - screen_height))
        
        for object in objects[:]:
            object.render()

        lava_x += lava_speed * 1.5
        lava_y = screen_height - 60 + math.sin(pygame.time.get_ticks() * 0.005) * 15
        if lava_x >= screen_width:
            lava_x = 0        
        screen.blit(lava, (lava_x, lava_y))
        screen.blit(lava, (lava_x - screen_width, lava_y))
        
        if not len(players):
            objects.clear()
            player1 = obj(screen_width / 2 - 40, 40, 40, 40, "red", True)
            player2 = obj(screen_width / 2 + 40, 40, 40, 40, "blue", True)
            objects.append(obj(screen_width / 2, 80, 200, 40, "gray", False))
            objects.append(player1)
            objects.append(player2)
            controlling = player1

            current_rule_cooldown = None
            current_score_cooldown = score_cooldown
            current_spawn_cooldown = spawn_cooldown
            lava_speed = 0
            score = 0
            dying = False
            generate_rule()

            menu = pygame.Surface((screen_width, screen_height))
            menu.set_alpha(200)
            menu.fill(("black"))
            screen.blit(menu, (0, 0))
            text = font.render("Climb of Doom and Despair", True, "white")
            screen.blit(text, (screen_width / 2 - text.get_width() // 2, 50))
            list_text(["You must climb platforms while escaping the rising lava!", "Switch between the 2 cubes using SHIFT. If one dies, you lose.", "After you switch cubes, you must avoid restrictions (in bottom left).", "Cube stamina depletes when moving. Cubes must meet to refuel it.", "WASD or arrow keys for moving/jumping and SPACE for jumping.", " ", "Press ENTER to start", f"High score: {high_score}"], font2, "gray", screen_width / 2, 150)
            if pygame.K_RETURN in keys: 
                players.append(player1)
                players.append(player2)
                lava_speed = 1
            
        else:
            current_score_cooldown -=1
            current_spawn_cooldown -= 1
            lava_speed = min(3, 1 + score * 0.01)
            background_y += lava_speed

            if not dying and not (len(rule) == 1 and current_rule_cooldown):
                if pygame.K_LSHIFT in keys:
                    if not last_frame_shifted:
                        play_sound("shift")
                        generate_rule()
                        last_frame_shifted = True
                        current_rule_cooldown = None
                        controlling.vel_x = 0
                        for player in players:
                            if controlling != player:
                                controlling = player
                                break                      
                else:
                    last_frame_shifted = False

                if pygame.K_SPACE in keys or pygame.K_w in keys or pygame.K_UP in keys:
                        controlling.jump()

                left = pygame.K_LEFT in keys or pygame.K_a in keys
                right = pygame.K_RIGHT in keys or pygame.K_d in keys

                if left and right:
                    controlling.vel_x = 0
                elif left:
                    controlling.vel_x = -8
                    check_with_rule("move left")
                elif right:
                    controlling.vel_x = 8
                    check_with_rule("move right")
                else:
                    controlling.vel_x = 0

                if current_score_cooldown <= 0:
                    current_score_cooldown = score_cooldown
                    score += 1
                    if score > high_score:
                        high_score = score
                if current_spawn_cooldown <= 0:
                    current_spawn_cooldown = spawn_cooldown
                    for i in range(3):
                        width = random.randint(80, 120)
                        height = 40
                        x = random.randint(int(width / 2), int(screen_width - width / 2))
                        y = -height
                        invalid = False
                        for other in objects:
                            if not other.is_player and (x - width / 2 - other.rect.x + other.rect.width / 2) ** 2 + (y + height / 2 - other.rect.y + other.rect.height / 2) ** 2 < 200 ** 2:
                                invalid = True
                                break
                        if not invalid:
                            plat = obj(x, y, width, height, ["yellow", "green", "purple", "orange"][random.randint(0, 3)], False)
                            objects.append(plat)
            else:
                controlling.vel_x = 0

            screen.blit(x_symbol, (20, screen_height - x_symbol.get_height() - 20))
            rule_text_x = 30 + x_symbol.get_width()
            for i, rule_item in enumerate(rule):
                color = "black"
                if i == 0:
                    color = "white"
                    if current_rule_cooldown:
                        if current_rule_cooldown % 15 < 7.5:
                            color = "red"
                        current_rule_cooldown -= 1
                        if current_rule_cooldown <= 0:
                            rule.remove(rule_item)
                            current_rule_cooldown = None
                text = font.render(rule_item if i == len(rule) - 1 else rule_item + ", ", True, color)
                screen.blit(text, (rule_text_x, screen_height - x_symbol.get_height() / 2 - text.get_height() / 2 - 20))
                rule_text_x += text.get_width()

            score_text = font2.render(f"Score: {score}", True, "white")
            high_score_text = font2.render(f"High: {high_score}", True, "yellow")
            screen.blit(score_text, (screen_width - score_text.get_width() - 20, 20))
            screen.blit(high_score_text, (screen_width - high_score_text.get_width() - 20, 60))
            if not len(rule):
                kill()
        pygame.display.flip()
        clock.tick(60)
        await asyncio.sleep(0)
asyncio.run(main())

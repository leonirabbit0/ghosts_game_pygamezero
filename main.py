import math
import random
from pygame.rect import Rect
from pgzero.builtins import Actor, keyboard, mouse, keys, music, sounds, Rect



TITLE = "Jumping Dino"
WIDTH = 640
HEIGHT = 480

GAME_STATE_MENU = 0
GAME_STATE_PLAYING = 1
GAME_STATE_WIN = 2

CAMERA_X = 0
CAMERA_Y = 0
CAMERA_CENTER_X = WIDTH // 2
CAMERA_CENTER_Y = HEIGHT // 2
GRAVITY = 0.8
MAX_FALL_SPEED = 10
JUMP_STRENGTH = -15
MOVE_SPEED = 4


game_state = GAME_STATE_MENU
is_music_on = True

class Character(Actor):
    """
    Classe base para herói e inimigos, lidando com animação,
    movimento horizontal e gravidade.
    """
    def __init__(self, image_prefix, pos, speed, move_range=None):
        super().__init__(f'{image_prefix}_idle_1', pos)

        self.image_prefix = image_prefix
        self.vx = 0
        self.vy = 0
        self.is_on_ground = False
        self.is_facing_right = True
        self.current_frame = 1
        self.animation_timer = 0
        self.animation_speed = 0.1
        self.move_speed = speed

        self.move_range = move_range
        if self.move_range:
            self.left_bound = self.x - self.move_range / 2
            self.right_bound = self.x + self.move_range / 2

        self.start_x = self.x

    def update_animation(self):
        """
        Alterna entre os sprites de animação (parado ou andando).
        """
        self.animation_timer += self.animation_speed
        

        is_moving = abs(self.vx) > 0.1 and self.is_on_ground
        
        if self.animation_timer >= 1:
            self.current_frame = 3 - self.current_frame 
            self.animation_timer = 0
            
        if is_moving:
            if self.is_facing_right:
                sprite_name = f'{self.image_prefix}_walk_right_{self.current_frame}'
            else:
                sprite_name = f'{self.image_prefix}_walk_left_{self.current_frame}'
        else:
            sprite_name = f'{self.image_prefix}_idle_{self.current_frame}'


        if not self.is_on_ground and self.image_prefix == 'player':
            if self.is_facing_right:
                sprite_name = f'{self.image_prefix}_fall_right_{self.current_frame}'
            else:
                sprite_name = f'{self.image_prefix}_fall_left_{self.current_frame}'

        self.image = sprite_name

        self.flip_x = not self.is_facing_right

    def apply_gravity(self):
        """
        Aplica a gravidade e limita a velocidade de queda.
        """
        if not self.is_on_ground and self.image_prefix != 'enemy':
            self.vy += GRAVITY
            if self.vy > MAX_FALL_SPEED:
                self.vy = MAX_FALL_SPEED

    def check_collision_platforms(self, platforms):
        """Verifica colisões com plataformas e ajusta a posição."""
        global game_state
        
        for p in platforms:
            if self._rect.colliderect(p._rect):
                # Verifica se é plataforma de vitória
                if p.is_win_platform:
                    game_state = GAME_STATE_WIN
                    continue

                if self.vy > 0 and self._rect.bottom <= p._rect.top + self.vy:
                    self._rect.bottom = p._rect.top
                    self.vy = 0
                    self.is_on_ground = True
                elif self.vy < 0 and self._rect.top >= p._rect.bottom + self.vy:
                    self._rect.top = p._rect.bottom
                    self.vy = 0
                
                if self.vx > 0:
                    self._rect.right = p._rect.left
                    self.vx = 0
                elif self.vx < 0:
                    self._rect.left = p._rect.right
                    self.vx = 0
        
        self.pos = self._rect.center

    def move_x(self):
        """Move a personagem horizontalmente."""
        new_rect = self._rect.move(self.vx, 0)
        self._rect = new_rect

    def move_y(self):
        """Move a personagem verticalmente."""
        new_rect = self._rect.move(0, self.vy)
        self._rect = new_rect
        if self.vy != 0:
            self.is_on_ground = False


    def update(self, platforms):
        self.move_y()
        self.check_collision_platforms(platforms)
        self.move_x()
        self.check_collision_platforms(platforms)
        self.update_animation()
        self.apply_gravity()


class Hero(Character):
    """
    O personagem controlável do jogador.
    """
    def __init__(self, pos):
        super().__init__('player', pos, MOVE_SPEED)
        self.can_jump = True

    def jump(self):
        """
        Permite que o herói pule.
        """
        if self.is_on_ground and self.can_jump:
            self.vy = JUMP_STRENGTH
            self.is_on_ground = False
            self.can_jump = False
            if is_music_on:
                sounds.jump.play()

    def handle_input(self):
        """
        Processa a entrada do teclado para o movimento.
        """
        self.vx = 0
        
        if keyboard.a:
            self.vx = -self.move_speed
            self.is_facing_right = False
        if keyboard.d:
            self.vx = self.move_speed
            self.is_facing_right = True

        if keyboard.k:
            self.jump()
        else:
            self.can_jump = True

class Enemy(Character):
    """
    Um inimigo que se move de um lado para o outro.
    """
    def __init__(self, pos, move_range=100):
        super().__init__('enemy', pos, MOVE_SPEED / 2, move_range)
        self.vx = self.move_speed

    def move_ai(self):
        """
        Lógica simples de movimento de patrulha.
        """
        if self.x > self.right_bound:
            self.vx = -self.move_speed
            self.is_facing_right = False
        elif self.x < self.left_bound:
            self.vx = self.move_speed
            self.is_facing_right = True
            
    def update(self, platforms):
        self.move_ai()
        super().update(platforms)



class Platform(Actor):
    """
    Um bloco de plataforma estático.
    """
    def __init__(self, pos, width=100, height=20, win_condition=False, type_='platform'):
        if win_condition:
            super().__init__('platform_win_1', pos)
            self.is_win_platform = True
            self.current_frame = 1
            self.animation_timer = 0
            self.animation_speed = 0.1
            self.type_ = type_
        else:
            super().__init__(type_, pos)
            self.is_win_platform = False
            self.type_ = type_

            
        original_center = self.pos 
        self.size = (width, height)
        self.center = original_center
    
    def update_animation(self):
        """
        Anima a plataforma de vitória.
        """
        if self.is_win_platform:
            self.animation_timer += self.animation_speed
            
            if self.animation_timer >= 1:
                self.current_frame = 3 - self.current_frame
                self.animation_timer = 0
            
            self.image = f'platform_win_{self.current_frame}'
        

class MenuButton(Actor):
    """
    Um botão clicável para o menu principal.
    """
    def __init__(self, image_name, pos, action):
        super().__init__(image_name, pos)
        self.action = action
        self.default_image = image_name

    def on_mouse_down(self, pos):
        """
        Verifica se o botão foi clicado e executa a ação.
        """
        if self.collidepoint(pos):
            if is_music_on:
                sounds.jump.play()
            self.action()
            return True
        return False
    
    def set_image(self, new_image):
        """Muda o sprite do botão (usado para Música On/Off)."""
        self.image = new_image


def init_game():
    """
    Cria todos os objetos do jogo para começar a jogar.
    """
    global hero, platforms, enemies
    
    hero = Hero((100, HEIGHT - 50))
    
    platforms = [
        Platform((80, 380), 100, 20, type_='platform_wall_left'),
        Platform((80, 280), 100, 20, type_='platform_wall_left'),
        Platform((80, 180), 100, 20, type_='platform_wall_left'),
        Platform((80, 80), 100, 20, type_='platform_wall_left'),
        Platform((80, 0), 100, 20, type_='platform_wall_left'),
        Platform((100, 480), 100, 20),
        Platform((200, 480), 100, 20),
        Platform((300, 480), 100, 20),
        Platform((400, 480), 100, 20),
        Platform((500, 480), 100, 20),
        Platform((600, 480), 100, 20),
        Platform((700, 480), 100, 20),
        Platform((800, 480), 100, 20),
        Platform((900, 480), 100, 20),
        Platform((1000, 480), 100, 20),
        Platform((1100, 480), 100, 20),
        Platform((1200, 300), 80, 20, win_condition=True),
    ]

    enemies = [
        Enemy((350, 330), 150),
        Enemy((500, 230), 50),
        Enemy((650, 330), 150),
        Enemy((800, 400), 175),
    ]

def start_game_action():
    """Ação do botão 'Começar o jogo'."""
    global game_state
    init_game()
    game_state = GAME_STATE_PLAYING

def toggle_music_action():
    """Ação do botão 'Música e sons ligados/desligados'."""
    global is_music_on
    is_music_on = not is_music_on

    if is_music_on:
        music.play("music")
        music_button.set_image('music_on')
    else:
        music.stop()
        music_button.set_image('music_off')

def click_win():
    global game_state
    game_state = GAME_STATE_MENU

def exit_game_action():
    """Ação do botão 'Saída'."""
    raise SystemExit

start_button = MenuButton('menu_play1', (WIDTH / 2, HEIGHT / 2 - 50), start_game_action)
music_button = MenuButton('music_on', ((WIDTH / 2 ) - 25, HEIGHT / 2 ), toggle_music_action)
exit_button = MenuButton('menu_quit', ((WIDTH / 2) + 25 , HEIGHT / 2 ), exit_game_action)

menu_buttons = [start_button, music_button, exit_button]

win_button = MenuButton('win', (WIDTH / 2, HEIGHT / 2 - 50), click_win)

title_image = Actor('ghosts')
title_image.center = (WIDTH / 2, 100)


def draw():
    """
    Função principal de desenho (chamada automaticamente).
    """
    screen.fill((0, 0, 0))
    
    if game_state == GAME_STATE_MENU:
        
        title_image.draw()
        for button in menu_buttons:
            button.draw()
            
    elif game_state == GAME_STATE_PLAYING:
        
        for p in platforms:
            p_na_tela = p._rect.move(-CAMERA_X, -CAMERA_Y)
            screen.blit(p.image, p_na_tela)

        for e in enemies:
            e_na_tela = e._rect.move(-CAMERA_X, -CAMERA_Y)
            screen.blit(e.image, e_na_tela) # Desenha o sprite na nova posição
            
        hero_na_tela = hero._rect.copy()
        hero_na_tela.center = (CAMERA_CENTER_X, CAMERA_CENTER_Y)
        screen.blit(hero.image, hero_na_tela)
        
        screen.draw.text("ESPAÇO: Pular | Setas: Mover", (10, 10), color="black")
    elif game_state == GAME_STATE_WIN:
        win_button.draw()


def update():
    """
    Função principal de atualização (chamada automaticamente).
    """
    global game_state, CAMERA_X, CAMERA_Y

    if game_state == GAME_STATE_MENU:
        if is_music_on and not music.is_playing("music"):
            music.play("music")
            
    elif game_state == GAME_STATE_PLAYING:
        # print(f"{hero.x}/{hero.y}")
        if hero.y > 750:
            sounds.hurt.play()
            game_state = GAME_STATE_MENU
            

        hero.handle_input()
        hero.update(platforms)

        CAMERA_X = hero.x - CAMERA_CENTER_X
        CAMERA_Y = hero.y - CAMERA_CENTER_Y


        for p in platforms:
            if hasattr(p, 'update_animation'):
                p.update_animation()

        for e in enemies:
            e.update(platforms)
            
        for e in enemies:
            if hero.colliderect(e):
                if is_music_on:
                    sounds.hurt.play()
                game_state = GAME_STATE_MENU
                
        if is_music_on and not music.is_playing("music"):
            music.play("music")

    

def on_mouse_down(pos):
    """
    Lida com cliques do mouse para o menu.
    """
    if game_state == GAME_STATE_MENU:
        for button in menu_buttons:
            button.on_mouse_down(pos)
    
    elif game_state == GAME_STATE_WIN:
        win_button.on_mouse_down(pos)

music.set_volume(0.6)
music.play("music")
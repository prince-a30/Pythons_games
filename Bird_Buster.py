import pygame
from pygame.locals import *
import random
import os
import cv2
import mediapipe as mp

# === Initialize ===
pygame.init()
pygame.mixer.init()

# Load Music
music_path = 'music/background_music.mp3'
if os.path.exists(music_path):
    pygame.mixer.music.load(music_path)
    pygame.mixer.music.set_volume(0.5)
    pygame.mixer.music.play(-1)

# === OpenCV & MediaPipe ===
cap = cv2.VideoCapture(0)
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

# === Game Setup ===

game_width = 1366
game_height = 768
padding_y = 50
screen = pygame.display.set_mode((game_width, game_height))
pygame.display.set_caption("Bird Buster")

black = (0, 0, 0)
red = (255, 0, 0)
yellow = (255, 255, 0)

bullet_cooldown = 400
last_bullet_time = pygame.time.get_ticks()
next_bird = pygame.time.get_ticks()
bird_spawn_gap = 1000

def scale_image(image, new_width):
    scale = new_width / image.get_width()
    return pygame.transform.scale(image, (new_width, int(image.get_height() * scale)))

# === Load Assets ===
bg = scale_image(pygame.image.load('images/bg.png').convert_alpha(), game_width)
airplane_images = [scale_image(pygame.image.load(f'images/player/fly{i}.png').convert_alpha(), 100) for i in range(2)]
heart_images = [scale_image(pygame.image.load(f'images/hearts/heart{i}.png').convert_alpha(), 40) for i in range(8)]

bird_colors = ['blue', 'grey', 'red', 'yellow']
bird_images = {
    color: [pygame.transform.flip(scale_image(pygame.image.load(f'images/birds/{color}{i}.png').convert_alpha(), 80), True, False)
            for i in range(4)] for color in bird_colors
}

logo_img = scale_image(pygame.image.load('images/logo.jpeg').convert_alpha(), 120)

# High Score Handling
high_score_file = "highscore.txt"
high_score = 0
if os.path.exists(high_score_file):
    try:
        with open(high_score_file) as f:
            high_score = int(f.read().strip())
    except:
        high_score = 0

# === Game Classes ===
class Player(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.x = x
        self.y = y
        self.lives = 3
        self.score = 0
        self.image_index = 0
        self.image_angle = 0

    def update(self):
        self.image_index = (self.image_index + 1) % len(airplane_images)
        self.image = pygame.transform.rotate(airplane_images[self.image_index], self.image_angle)
        self.rect = self.image.get_rect(topleft=(self.x, self.y))

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.x = x
        self.y = y
        self.radius = 7
        self.speed = 7
        self.rect = Rect(x, y, 20, 20)

    def draw(self):
        pygame.draw.circle(screen, yellow, (self.x, self.y), self.radius)

    def update(self):
        self.x += self.speed
        self.rect.x = self.x
        if self.x > game_width:
            self.kill()

class Bird(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.x = game_width
        self.y = random.randint(padding_y, game_height - padding_y * 2)
        self.color = random.choice(bird_colors)
        self.image_index = 0
        self.speed = 4 + player.score * 0.15
        self.image = bird_images[self.color][self.image_index]
        self.rect = self.image.get_rect(topleft=(self.x, self.y))

    def update(self):
        self.x -= self.speed
        self.image_index += 0.25
        if self.image_index >= len(bird_images[self.color]):
            self.image_index = 0
        self.image = bird_images[self.color][int(self.image_index)]
        self.rect.x = self.x

        if pygame.sprite.spritecollide(self, bullet_group, True):
            self.kill()
            player.score += 1

        if self.x < 0:
            self.kill()
            player.lives -= 1

# === Sprite Groups ===
player_group = pygame.sprite.Group()
bullet_group = pygame.sprite.Group()
bird_group = pygame.sprite.Group()
player = Player(30, game_height // 2)
player_group.add(player)

# === Game Loop ===
clock = pygame.time.Clock()
fps = 120
running = True
heart_index = 0
bg_scroll = 0

cv2.namedWindow("Camera View", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Camera View", 400, 300)

while running:
    clock.tick(fps)
    screen.fill(black)
    keys = pygame.key.get_pressed()

    for event in pygame.event.get():
        if event.type == QUIT:
            running = False

    # === Manual Arrow Key Movement ===
    if keys[K_UP]:
        player.y -= 5
    if keys[K_DOWN]:
        player.y += 5
    player.y = max(padding_y, min(game_height - padding_y - 60, player.y))

    # === Hand Detection + Camera Preview ===
    ret, frame = cap.read()
    if ret:
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)

        if result.multi_hand_landmarks:
            hand_landmarks = result.multi_hand_landmarks[0]
            h, w, _ = frame.shape
            finger_y = int(hand_landmarks.landmark[8].y * h)
            mapped_y = int((finger_y / h) * game_height)
            if not (keys[K_UP] or keys[K_DOWN]):
                player.y = max(padding_y, min(game_height - padding_y - 60, mapped_y))

            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

        cv2.imshow("Camera View", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            running = False
            break

    # === Auto Shoot ===
    if last_bullet_time + bullet_cooldown < pygame.time.get_ticks():
        bullet_group.add(Bullet(player.x + 100, player.y + 30))
        last_bullet_time = pygame.time.get_ticks()

    # === Bird Spawn ===
    if next_bird < pygame.time.get_ticks():
        bird_group.add(Bird())
        next_bird = pygame.time.get_ticks() + max(500, bird_spawn_gap - player.score * 20)

    # === Drawing Everything ===
    screen.blit(bg, (0 - bg_scroll, 0))
    screen.blit(bg, (game_width - bg_scroll, 0))
    bg_scroll = (bg_scroll + 1) % game_width

    player_group.update()
    player_group.draw(screen)

    bullet_group.update()
    for bullet in bullet_group:
        bullet.draw()

    bird_group.update()
    bird_group.draw(screen)

    for i in range(player.lives):
        index = int(heart_index) if not (player.lives == 1 and (pygame.time.get_ticks() // 300) % 2 == 0) else 0
        heart_img = heart_images[index]
        screen.blit(heart_img, (10 + i * (heart_img.get_width() + 10), 10))

    heart_index = (heart_index + 0.1) % len(heart_images)

    font = pygame.font.Font(None, 28)
    screen.blit(font.render(f"Score: {player.score}", True, black), (180, 20))
    screen.blit(font.render(f"High Score: {high_score}", True, black), (300, 20))

    heading_font = pygame.font.Font(None, 32)
    screen.blit(heading_font.render("Career Mahakumbh (Cimage)", True, red), (game_width//2 - 160, 20))

    screen.blit(logo_img, (game_width - logo_img.get_width() - 10, 10))
    pygame.display.update()

    if player.score > high_score:
        high_score = player.score
        with open(high_score_file, "w") as f:
            f.write(str(high_score))

    # Game Over Screen
    while player.lives <= 0:
        clock.tick(fps)
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False

        msg = pygame.font.Font(None, 40).render("Game Over. Play Again? (Y/N)", True, red)
        screen.blit(msg, (game_width//2 - msg.get_width()//2, game_height//2))
        pygame.display.update()

        keys = pygame.key.get_pressed()
        if keys[K_y]:
            player_group.empty()
            bullet_group.empty()
            bird_group.empty()
            player = Player(30, game_height // 2)
            player_group.add(player)
            break
        elif keys[K_n]:
            running = False
            break

# === Cleanup ===
cap.release()
cv2.destroyAllWindows()
pygame.quit()

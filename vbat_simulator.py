import pygame
import math
import sys
from enum import Enum
from collections import deque

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 1400
SCREEN_HEIGHT = 900
FPS = 60
PIXEL_SCALE = 0.5  # Each pixel represents 0.5 nautical miles

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
DARK_GREEN = (0, 180, 0)
RED = (255, 0, 0)
BLUE = (0, 100, 255)
YELLOW = (255, 255, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
DARK_BLUE = (0, 50, 150)

# Sensor types
class SensorType(Enum):
    FIXED_APERTURE = 1
    SIDE_SCAN = 2
    FORWARD_SWEEP = 3
    CIRCULAR_SWEEP = 4

# Aircraft speed in pixels per frame (60 knots converted)
AIRCRAFT_SPEED = 3  # pixels per frame

class Aircraft:
    def __init__(self, x, y, sensor_type=SensorType.FIXED_APERTURE):
        self.x = x
        self.y = y
        self.angle = 0  # in degrees
        self.sensor_type = sensor_type
        self.speed = AIRCRAFT_SPEED
        self.trail = deque(maxlen=500)  # Store recent positions for visualization
        self.frame_count = 0  # For timing sweep patterns
        
    def update(self, keys):
        # Rotation (turn left/right)
        if keys[pygame.K_LEFT]:
            self.angle -= 5
        if keys[pygame.K_RIGHT]:
            self.angle += 5
        
        # Aircraft always moves forward continuously at 60 knots
        rad = math.radians(self.angle)
        self.x += self.speed * math.cos(rad)
        self.y -= self.speed * math.sin(rad)
        
        # Keep within bounds
        self.x = max(50, min(SCREEN_WIDTH - 50, self.x))
        self.y = max(50, min(SCREEN_HEIGHT - 50, self.y))
        
        self.trail.append((self.x, self.y))
        self.frame_count += 1
    
    def get_sensor_footprint(self):
        """Returns list of points covered by the sensor"""
        points = []
        rad = math.radians(self.angle)
        
        if self.sensor_type == SensorType.FIXED_APERTURE:
            # 15nm to each side, facing forward from aircraft nose
            # Narrow cone ahead of the aircraft
            width = 60  # 15nm each side at base
            length = 100  # 50nm depth
            
            # Create cone shape pointing forward
            for i in range(-width//2, width//2):
                for j in range(0, length):
                    # Taper the beam as it goes forward
                    taper = (length - j) / length
                    offset_x = i * taper
                    offset_y = j
                    
                    # Rotate offset based on aircraft angle
                    rot_x = offset_x * math.cos(rad) - offset_y * math.sin(rad)
                    rot_y = offset_x * math.sin(rad) + offset_y * math.cos(rad)
                    px = int(self.x + rot_x)
                    py = int(self.y - rot_y)
                    if 0 <= px < SCREEN_WIDTH and 0 <= py < SCREEN_HEIGHT:
                        points.append((px, py))
        
        elif self.sensor_type == SensorType.SIDE_SCAN:
            # Step-stare cycle: scans in discrete steps
            # Cycle through 8 positions (step every ~0.75 seconds)
            step_duration = int(45)  # frames per step
            step_index = (self.frame_count // step_duration) % 8
            
            # Generate coverage for current step
            radius = 60  # 30nm
            # Each step covers a 22.5 degree slice (180/8)
            angle_start = step_index * 22.5 + self.angle
            angle_end = (step_index + 1) * 22.5 + self.angle
            
            for angle in range(int(angle_start), int(angle_end), 1):
                for dist in range(0, radius, 2):
                    sensor_rad = math.radians(angle)
                    px = int(self.x + dist * math.cos(sensor_rad))
                    py = int(self.y - dist * math.sin(sensor_rad))
                    if 0 <= px < SCREEN_WIDTH and 0 <= py < SCREEN_HEIGHT:
                        points.append((px, py))
        
        elif self.sensor_type == SensorType.FORWARD_SWEEP:
            # 180-degree sweep every 4 minutes (14,400 frames at 60fps)
            # Thin sweeping beam
            sweep_period = 14400  # frames
            sweep_angle = (self.frame_count % sweep_period) / sweep_period * 180 - 90
            
            # Draw a thin sweeping beam
            radius = 60  # 30nm range
            beam_width = 3  # degrees
            
            for angle_offset in range(int(sweep_angle - beam_width/2), int(sweep_angle + beam_width/2)):
                for dist in range(0, radius, 1):
                    sensor_rad = math.radians(angle_offset + self.angle)
                    px = int(self.x + dist * math.cos(sensor_rad))
                    py = int(self.y - dist * math.sin(sensor_rad))
                    if 0 <= px < SCREEN_WIDTH and 0 <= py < SCREEN_HEIGHT:
                        points.append((px, py))
        
        elif self.sensor_type == SensorType.CIRCULAR_SWEEP:
            # Complete 360-degree rotation every 8 minutes (28,800 frames at 60fps)
            # Thin sweeping beam orbiting around aircraft
            orbit_period = 28800  # frames
            sweep_angle = (self.frame_count % orbit_period) / orbit_period * 360
            
            # Draw a thin sweeping beam
            radius = 60  # 30nm range
            beam_width = 3  # degrees
            
            for angle_offset in range(int(sweep_angle - beam_width/2), int(sweep_angle + beam_width/2)):
                for dist in range(0, radius, 1):
                    sensor_rad = math.radians(angle_offset)
                    px = int(self.x + dist * math.cos(sensor_rad))
                    py = int(self.y - dist * math.sin(sensor_rad))
                    if 0 <= px < SCREEN_WIDTH and 0 <= py < SCREEN_HEIGHT:
                        points.append((px, py))
        
        return points
    
    def draw(self, surface):
        # Draw aircraft body
        rad = math.radians(self.angle)
        nose_x = self.x + 15 * math.cos(rad)
        nose_y = self.y - 15 * math.sin(rad)
        rear_x = self.x - 10 * math.cos(rad)
        rear_y = self.y + 10 * math.sin(rad)
        left_x = self.x - 5 * math.sin(rad)
        left_y = self.y - 5 * math.cos(rad)
        right_x = self.x + 5 * math.sin(rad)
        right_y = self.y + 5 * math.cos(rad)
        
        aircraft_points = [(nose_x, nose_y), (left_x, left_y), (rear_x, rear_y), (right_x, right_y)]
        pygame.draw.polygon(surface, BLUE, aircraft_points)
        pygame.draw.circle(surface, YELLOW, (int(self.x), int(self.y)), 5)
        
        # Draw trail
        if len(self.trail) > 1:
            for i in range(len(self.trail) - 1):
                pygame.draw.line(surface, (100, 150, 255), self.trail[i], self.trail[i + 1], 2)
        
        # Draw heading indicator
        heading_x = self.x + 30 * math.cos(rad)
        heading_y = self.y - 30 * math.sin(rad)
        pygame.draw.line(surface, RED, (self.x, self.y), (heading_x, heading_y), 2)


class Simulation:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("V-BAT Maritime Search Simulator")
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Covered area tracking (using set for efficiency)
        self.covered_pixels = set()
        
        # Aircraft
        self.aircraft = Aircraft(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, SensorType.FIXED_APERTURE)
        
        # Stats
        self.elapsed_time = 0
        self.max_endurance = 36000  # 10 hours in frames (60 fps)
        
        # Create a surface for persistent coverage visualization
        self.coverage_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.coverage_surface.fill(BLACK)
        
        # UI
        self.font_large = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)
        self.sensor_names = {
            SensorType.FIXED_APERTURE: "Fixed Aperture (15nm each side)",
            SensorType.SIDE_SCAN: "Side-Scan Step Stare (30nm single-sided)",
            SensorType.FORWARD_SWEEP: "Forward-Looking Sweep (180° / 30nm)",
            SensorType.CIRCULAR_SWEEP: "Circular Sweep (360° / 30nm)"
        }
    
    def calculate_area_nm2(self):
        """Calculate covered area in nautical miles squared"""
        # Each pixel represents 0.5nm, so area per pixel is 0.25 nm²
        return len(self.covered_pixels) * 0.25
    
    def draw_ui(self):
        """Draw user interface"""
        ui_surface = pygame.Surface((SCREEN_WIDTH, 150))
        ui_surface.fill(DARK_BLUE)
        
        # Title
        title = self.font_large.render("V-BAT Maritime Search Simulator", True, WHITE)
        ui_surface.blit(title, (20, 10))
        
        # Current sensor and stats
        hours = self.elapsed_time / (60 * 60 * FPS)
        minutes = (self.elapsed_time % (60 * 60 * FPS)) / (60 * FPS)
        time_text = f"Time: {int(hours):02d}:{int(minutes):02d} / 10:00"
        area_nm2 = self.calculate_area_nm2()
        sensor_text = f"Sensor: {self.sensor_names[self.aircraft.sensor_type]}"
        area_text = f"Coverage: {area_nm2:,.1f} nm²  |  Pixels: {len(self.covered_pixels):,}"
        
        time_surf = self.font_small.render(time_text, True, YELLOW)
        sensor_surf = self.font_small.render(sensor_text, True, WHITE)
        area_surf = self.font_small.render(area_text, True, GREEN)
        
        ui_surface.blit(sensor_surf, (20, 50))
        ui_surface.blit(time_surf, (20, 75))
        ui_surface.blit(area_surf, (20, 100))
        
        # Controls hint
        controls_text = "Controls: ← → (Turn) | 1-4 (Sensor Mode) | R (Reset) | Q (Quit)"
        controls_surf = self.font_small.render(controls_text, True, LIGHT_GRAY)
        ui_surface.blit(controls_surf, (800, 10))
        
        sensor_info = "Efficiency: Use optimal flight patterns to minimize overlap"
        sensor_surf = self.font_small.render(sensor_info, True, LIGHT_GRAY)
        ui_surface.blit(sensor_surf, (800, 40))
        
        self.screen.blit(ui_surface, (0, SCREEN_HEIGHT - 150))
        
        # Draw sensor info box
        info_text = "[1] Fixed  [2] Side-Scan  [3] Sweep  [4] Circular"
        info_surf = self.font_small.render(info_text, True, YELLOW)
        self.screen.blit(info_surf, (20, SCREEN_HEIGHT - 35))
    
    def draw_sensor_footprint(self):
        """Draw the current sensor footprint"""
        points = self.aircraft.get_sensor_footprint()
        
        # Create a temporary surface for the sensor visualization
        sensor_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        
        # Draw sensor footprint
        for point in points:
            pygame.draw.circle(sensor_surface, (0, 100, 255, 60), point, 2)
        
        self.screen.blit(sensor_surface, (0, 0))
    
    def handle_input(self):
        """Handle all input"""
        keys = pygame.key.get_pressed()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    self.running = False
                if event.key == pygame.K_1:
                    self.aircraft.sensor_type = SensorType.FIXED_APERTURE
                if event.key == pygame.K_2:
                    self.aircraft.sensor_type = SensorType.SIDE_SCAN
                if event.key == pygame.K_3:
                    self.aircraft.sensor_type = SensorType.FORWARD_SWEEP
                if event.key == pygame.K_4:
                    self.aircraft.sensor_type = SensorType.CIRCULAR_SWEEP
                if event.key == pygame.K_r:
                    self.reset()
        
        self.aircraft.update(keys)
    
    def update_coverage(self):
        """Update covered area"""
        points = self.aircraft.get_sensor_footprint()
        for point in points:
            self.covered_pixels.add(point)
    
    def draw(self):
        """Draw everything"""
        self.screen.fill(BLACK)
        
        # Draw ocean background (gradient effect)
        for y in range(SCREEN_HEIGHT - 150):
            color_val = int(10 + y * 0.05)
            pygame.draw.line(self.screen, (0, color_val, color_val), (0, y), (SCREEN_WIDTH, y))
        
        # Draw covered area
        for point in self.covered_pixels:
            pygame.draw.circle(self.screen, GREEN, point, 1)
        
        # Draw sensor footprint
        self.draw_sensor_footprint()
        
        # Draw aircraft
        self.aircraft.draw(self.screen)
        
        # Draw coordinates
        coord_text = self.font_small.render(f"Pos: ({self.aircraft.x:.1f}, {self.aircraft.y:.1f})", True, WHITE)
        self.screen.blit(coord_text, (SCREEN_WIDTH - 300, SCREEN_HEIGHT - 140))
        
        # Draw UI
        self.draw_ui()
        
        pygame.display.flip()
    
    def reset(self):
        """Reset simulation"""
        self.covered_pixels.clear()
        self.elapsed_time = 0
        self.aircraft = Aircraft(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, self.aircraft.sensor_type)
    
    def run(self):
        """Main simulation loop"""
        while self.running:
            self.handle_input()
            self.update_coverage()
            self.draw()
            
            self.elapsed_time += 1
            
            # Check if endurance exceeded (10 hours)
            if self.elapsed_time >= self.max_endurance:
                print(f"Endurance exceeded! Final coverage: {self.calculate_area_nm2():.1f} nm²")
                self.elapsed_time = self.max_endurance
            
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    sim = Simulation()
    sim.run()

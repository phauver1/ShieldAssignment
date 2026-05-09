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
PIXEL_SCALE = 1  # Each pixel represents 0.5 nautical miles

# Aircraft speed in pixels per second at 6000 knots (x100 speed)
AIRCRAFT_SPEED = (60.0 / 3600.0) * (1.0 / PIXEL_SCALE)  # 6000 nm/h => ~3.33 px/s
ROTATION_SPEED = 30  # degrees per second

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

class Aircraft:
    def __init__(self, x, y, sensor_type=SensorType.FIXED_APERTURE):
        self.x = x
        self.y = y
        self.angle = 0  # in degrees
        self.sensor_type = sensor_type
        self.speed = AIRCRAFT_SPEED
        self.trail = deque(maxlen=500)  # Store recent positions for visualization
        self.time_seconds = 0.0  # For timing sweep patterns
        
    def update(self, keys, dt):
        turn = 0
        if keys[pygame.K_LEFT]:
            turn = -1
        if keys[pygame.K_RIGHT]:
            turn = 1
        self.apply_control(turn, dt)
    
    def apply_control(self, turn_action, dt):
        # Only heading is controlled; forward speed is fixed and constant.
        if turn_action < 0:
            self.angle -= ROTATION_SPEED * dt
        elif turn_action > 0:
            self.angle += ROTATION_SPEED * dt
        
        # Aircraft always moves forward continuously at 60 knots
        rad = math.radians(self.angle)
        self.x += self.speed * math.cos(rad) * dt
        self.y -= self.speed * math.sin(rad) * dt
        
        # Keep within bounds
        self.x = max(50, min(SCREEN_WIDTH - 50, self.x))
        self.y = max(50, min(SCREEN_HEIGHT - 50, self.y))
        
        self.trail.append((self.x, self.y))
        self.time_seconds += dt
    
    def get_sensor_footprint(self):
        """Returns list of points covered by the sensor"""
        points = []
        rad = math.radians(self.angle)
        
        if self.sensor_type == SensorType.FIXED_APERTURE:
            # 15nm to each side, facing forward from aircraft nose
            radius = 30  # 15nm range
            beam_width = 90  # wide shallow beam

            beam1 = (self.angle-90.,self.angle-70.)
            beam2 = (self.angle-50.,self.angle-30.)
            beam3 = (self.angle-10.,self.angle+10.)
            beam4 = (self.angle+30.,self.angle+50.)
            beam5 = (self.angle+70.,self.angle+90.)
            beams = [beam1, beam2, beam3, beam4, beam5]
            for (start_angle, end_angle) in beams:
                for angle in range(int(start_angle), int(end_angle), 1):
                    for dist in range(0, radius, 1):
                        sensor_rad = math.radians(angle)
                        px = int(self.x + dist * math.cos(sensor_rad))
                        py = int(self.y - dist * math.sin(sensor_rad))
                        if 0 <= px < SCREEN_WIDTH and 0 <= py < SCREEN_HEIGHT:
                            points.append((px, py))

        
        elif self.sensor_type == SensorType.SIDE_SCAN:
            # Port-side step-stare alternating between a wide short beam and a narrow long beam
            cycle_period = 8.0  # seconds for a full wide/narrow cycle
            half_cycle = cycle_period / 2.0
            cycle_time = self.time_seconds % cycle_period
            is_long_beam = cycle_time >= half_cycle
            
            if is_long_beam:
                radius = 60  # 30nm range
                beam_width = 15  # narrow beam
            else:
                radius = 30  # 15nm range
                beam_width = 90  # wide shallow beam
            
            port_angle = self.angle + 90
            start_angle = port_angle - beam_width / 2
            end_angle = port_angle + beam_width / 2
            
            for angle in range(int(start_angle), int(end_angle), 1):
                for dist in range(0, radius, 1):
                    sensor_rad = math.radians(angle)
                    px = int(self.x + dist * math.cos(sensor_rad))
                    py = int(self.y - dist * math.sin(sensor_rad))
                    if 0 <= px < SCREEN_WIDTH and 0 <= py < SCREEN_HEIGHT:
                        points.append((px, py))
        
        elif self.sensor_type == SensorType.FORWARD_SWEEP:
            # 180-degree bidirectional sweep every 4 minutes using real time
            # Sweeps forward for 2 minutes, then backward for 2 minutes
            sweep_period = 4 * 60  # seconds
            normalized_time = (self.time_seconds % sweep_period) / sweep_period  # [0, 1]
            
            # Create triangular wave: sweeps forward (0->1), then backward (1->0)
            sweep_fraction = 1 - abs(2 * normalized_time - 1)  # [0, 1]
            sweep_angle = sweep_fraction * 180 - 90  # [-90, 90]
            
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
            # Complete 360-degree rotation every 8 minutes using real time
            orbit_period = 8 * 60  # seconds
            sweep_angle = (self.time_seconds % orbit_period) / orbit_period * 360
            
            # Draw a thin sweeping beam relative to aircraft orientation
            radius = 60  # 30nm range
            beam_width = 3  # degrees
            
            for angle_offset in range(int(sweep_angle - beam_width/2), int(sweep_angle + beam_width/2)):
                for dist in range(0, radius, 1):
                    sensor_rad = math.radians(angle_offset + self.angle)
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
    def __init__(self, enable_display=True):
        self.enable_display = enable_display
        if self.enable_display:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
            pygame.display.set_caption("V-BAT Maritime Search Simulator")
        else:
            self.screen = None
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Covered area tracking (using set for efficiency)
        self.covered_pixels = set()
        
        # Aircraft
        self.aircraft = Aircraft(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, SensorType.FIXED_APERTURE)
        
        # Stats
        self.elapsed_time = 0.0
        self.max_endurance = 10 * 3600  # 10 hours in seconds
        
        # Speed control
        self.speed_multiplier = 1.0  # Default 1x speed
        self.slider_dragging = False
        self.slider_x = 800  # Slider position in UI
        self.slider_width = 300
        self.slider_min_speed = 0.5
        self.slider_max_speed = 200.0
        
        # Zoom control
        self.zoom_level = 1.0  # Default 1x zoom (1 pixel = 0.5 nm)
        self.zoom_slider_dragging = False
        self.zoom_min = 0.1  # 10x zoomed out (1 pixel = 5 nm)
        self.zoom_max = 10.0  # 10x zoomed in (1 pixel = 0.05 nm)
        
        # Pause and fullscreen
        self.paused = False
        self.fullscreen = False
        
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
    
    def world_to_screen(self, world_x, world_y):
        """Convert world coordinates to screen coordinates based on zoom and aircraft position"""
        # Center the view on the aircraft
        center_x = self.aircraft.x
        center_y = self.aircraft.y
        
        # Calculate offset from center
        offset_x = world_x - center_x
        offset_y = world_y - center_y
        
        # Apply zoom
        scaled_x = offset_x * self.zoom_level
        scaled_y = offset_y * self.zoom_level
        
        # Convert to screen coordinates (center of screen + scaled offset)
        screen_center_x = SCREEN_WIDTH // 2
        screen_center_y = (SCREEN_HEIGHT - 180) // 2  # Account for UI height
        
        screen_x = screen_center_x + scaled_x
        screen_y = screen_center_y + scaled_y
        
        return int(screen_x), int(screen_y)
    
    def calculate_area_nm2(self):
        """Calculate covered area in nautical miles squared"""
        # Each pixel represents 0.5nm, so area per pixel is 0.25 nm²
        return len(self.covered_pixels) * 0.25
    
    def draw_ui(self):
        """Draw user interface"""
        ui_height = 180  # Increased from 150 to prevent overlap
        ui_surface = pygame.Surface((SCREEN_WIDTH, ui_height))
        ui_surface.fill(DARK_BLUE)
        
        # Title
        title = self.font_large.render("V-BAT Maritime Search Simulator", True, WHITE)
        ui_surface.blit(title, (20, 10))
        
        # Current sensor and stats
        hours = int(self.elapsed_time // 3600)
        minutes = int((self.elapsed_time % 3600) // 60)
        time_text = f"Time: {hours:02d}:{minutes:02d} / 10:00"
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
        controls_text = "Controls: ← → (Turn) | 1-4 (Sensor) | R (Reset) | SPACE (Pause) | F11 (Fullscreen) | Q (Quit)"
        controls_surf = self.font_small.render(controls_text, True, LIGHT_GRAY)
        ui_surface.blit(controls_surf, (20, 125))
        
        sensor_info = "Efficiency: Use optimal flight patterns to minimize overlap"
        sensor_surf = self.font_small.render(sensor_info, True, LIGHT_GRAY)
        ui_surface.blit(sensor_surf, (20, 150))
        
        # Speed control slider
        speed_text = f"Speed: {self.speed_multiplier:.1f}x"
        speed_surf = self.font_small.render(speed_text, True, YELLOW)
        ui_surface.blit(speed_surf, (800, 10))
        
        # Draw slider background
        pygame.draw.rect(ui_surface, GRAY, (800, 70, self.slider_width, 20))
        pygame.draw.rect(ui_surface, WHITE, (800, 70, self.slider_width, 20), 2)
        
        # Calculate slider handle position
        log_min = math.log(self.slider_min_speed)
        log_max = math.log(self.slider_max_speed)
        log_current = math.log(max(self.slider_min_speed, self.speed_multiplier))
        slider_ratio = (log_current - log_min) / (log_max - log_min)
        handle_x = 800 + int(slider_ratio * self.slider_width)
        
        # Draw slider handle
        pygame.draw.circle(ui_surface, YELLOW, (handle_x, 80), 8)
        pygame.draw.circle(ui_surface, WHITE, (handle_x, 80), 8, 2)
        
        # Speed labels
        min_label = self.font_small.render("0.5x", True, LIGHT_GRAY)
        max_label = self.font_small.render("200x", True, LIGHT_GRAY)
        ui_surface.blit(min_label, (790, 95))
        ui_surface.blit(max_label, (1080, 95))
        
        # Zoom control slider
        zoom_text = f"Zoom: {self.zoom_level:.1f}x"
        zoom_surf = self.font_small.render(zoom_text, True, YELLOW)
        ui_surface.blit(zoom_surf, (400, 10))
        
        # Draw zoom slider background
        pygame.draw.rect(ui_surface, GRAY, (400, 70, 300, 20))
        pygame.draw.rect(ui_surface, WHITE, (400, 70, 300, 20), 2)
        
        # Calculate zoom slider handle position
        zoom_ratio = (self.zoom_level - self.zoom_min) / (self.zoom_max - self.zoom_min)
        zoom_handle_x = 400 + int(zoom_ratio * 300)
        
        # Draw zoom slider handle
        pygame.draw.circle(ui_surface, YELLOW, (zoom_handle_x, 80), 8)
        pygame.draw.circle(ui_surface, WHITE, (zoom_handle_x, 80), 8, 2)
        
        # Zoom labels
        zoom_min_label = self.font_small.render("0.1x", True, LIGHT_GRAY)
        zoom_max_label = self.font_small.render("10x", True, LIGHT_GRAY)
        ui_surface.blit(zoom_min_label, (390, 95))
        ui_surface.blit(zoom_max_label, (680, 95))
        
        # Pause indicator
        if self.paused:
            pause_text = "PAUSED"
            pause_surf = self.font_large.render(pause_text, True, RED)
            ui_surface.blit(pause_surf, (SCREEN_WIDTH // 2 - 60, 10))
        
        self.screen.blit(ui_surface, (0, SCREEN_HEIGHT - ui_height))
        
        # Draw sensor info box
        info_text = "[1] Fixed  [2] Side-Scan  [3] Sweep  [4] Circular"
        info_surf = self.font_small.render(info_text, True, YELLOW)
        self.screen.blit(info_surf, (20, SCREEN_HEIGHT - 35))
    
    def draw_sensor_footprint(self, surface):
        """Draw the current sensor footprint"""
        points = self.aircraft.get_sensor_footprint()
        
        # Draw sensor footprint (transformed to screen coordinates)
        for point in points:
            screen_x, screen_y = self.world_to_screen(point[0], point[1])
            if 0 <= screen_x < SCREEN_WIDTH and 0 <= screen_y < SCREEN_HEIGHT - 180:
                radius = max(1, int(2 * self.zoom_level))
                pygame.draw.circle(surface, (0, 100, 255, 60), (screen_x, screen_y), radius)
    
    def draw_aircraft(self, surface):
        """Draw the aircraft using world-to-screen transformation"""
        # Draw aircraft body
        rad = math.radians(self.aircraft.angle)
        nose_x = self.aircraft.x + 15 * math.cos(rad)
        nose_y = self.aircraft.y - 15 * math.sin(rad)
        rear_x = self.aircraft.x - 10 * math.cos(rad)
        rear_y = self.aircraft.y + 10 * math.sin(rad)
        left_x = self.aircraft.x - 5 * math.sin(rad)
        left_y = self.aircraft.y - 5 * math.cos(rad)
        right_x = self.aircraft.x + 5 * math.sin(rad)
        right_y = self.aircraft.y + 5 * math.cos(rad)
        
        # Transform all points to screen coordinates
        aircraft_points = []
        for wx, wy in [(nose_x, nose_y), (left_x, left_y), (rear_x, rear_y), (right_x, right_y)]:
            sx, sy = self.world_to_screen(wx, wy)
            aircraft_points.append((sx, sy))
        
        pygame.draw.polygon(surface, BLUE, aircraft_points)
        
        # Draw center circle
        center_x, center_y = self.world_to_screen(self.aircraft.x, self.aircraft.y)
        radius = max(3, int(5 * self.zoom_level))
        pygame.draw.circle(surface, YELLOW, (center_x, center_y), radius)
        
        # Draw trail
        if len(self.aircraft.trail) > 1:
            trail_points = []
            for wx, wy in self.aircraft.trail:
                sx, sy = self.world_to_screen(wx, wy)
                trail_points.append((sx, sy))
            for i in range(len(trail_points) - 1):
                pygame.draw.line(surface, (100, 150, 255), trail_points[i], trail_points[i + 1], max(1, int(2 * self.zoom_level)))
        
        # Draw heading indicator
        heading_x = self.aircraft.x + 30 * math.cos(rad)
        heading_y = self.aircraft.y - 30 * math.sin(rad)
        start_x, start_y = self.world_to_screen(self.aircraft.x, self.aircraft.y)
        end_x, end_y = self.world_to_screen(heading_x, heading_y)
        pygame.draw.line(surface, RED, (start_x, start_y), (end_x, end_y), max(1, int(2 * self.zoom_level)))
    
    def draw_scale_marker(self, surface):
        """Draw a scale marker showing current zoom level"""
        # Position in bottom-left of view area
        scale_x = 20
        scale_y = (SCREEN_HEIGHT - 180) - 60
        
        # Calculate scale: show a 10-pixel line representing actual distance
        pixels_on_screen = 100  # Length of scale bar in pixels
        nautical_miles = pixels_on_screen / self.zoom_level * 0.5  # Convert to nautical miles
        
        # Draw scale bar
        pygame.draw.line(surface, WHITE, (scale_x, scale_y), (scale_x + pixels_on_screen, scale_y), 3)
        pygame.draw.line(surface, WHITE, (scale_x, scale_y - 5), (scale_x, scale_y + 5), 3)
        pygame.draw.line(surface, WHITE, (scale_x + pixels_on_screen, scale_y - 5), (scale_x + pixels_on_screen, scale_y + 5), 3)
        
        # Draw scale text
        scale_text = f"{nautical_miles:.1f} nm"
        scale_surf = self.font_small.render(scale_text, True, WHITE)
        surface.blit(scale_surf, (scale_x, scale_y - 25))
    
    def handle_input(self, dt):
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
                if event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left mouse button
                    mouse_x, mouse_y = event.pos
                    # Check if clicking on slider (UI is at bottom, y > SCREEN_HEIGHT - 180)
                    if mouse_y > SCREEN_HEIGHT - 180:
                        ui_mouse_x = mouse_x
                        ui_mouse_y = mouse_y - (SCREEN_HEIGHT - 180)
                        # Speed slider area: x=800-1100, y=70-90
                        if 800 <= ui_mouse_x <= 1100 and 70 <= ui_mouse_y <= 90:
                            self.slider_dragging = True
                            self.update_speed_from_slider(ui_mouse_x)
                        # Zoom slider area: x=400-700, y=70-90
                        elif 400 <= ui_mouse_x <= 700 and 70 <= ui_mouse_y <= 90:
                            self.zoom_slider_dragging = True
                            self.update_zoom_from_slider(ui_mouse_x)
            if event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    self.slider_dragging = False
                    self.zoom_slider_dragging = False
            if event.type == pygame.MOUSEMOTION:
                if self.slider_dragging:
                    mouse_x, mouse_y = event.pos
                    self.update_speed_from_slider(mouse_x)
                if self.zoom_slider_dragging:
                    mouse_x, mouse_y = event.pos
                    self.update_zoom_from_slider(mouse_x)
        
        self.aircraft.update(keys, dt)
    
    def toggle_fullscreen(self):
        """Toggle between windowed and fullscreen mode"""
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("V-BAT Maritime Search Simulator")
    
    def update_speed_from_slider(self, mouse_x):
        """Update speed multiplier based on slider position"""
        # Slider range: 800 to 1100 pixels
        slider_pos = max(0, min(1, (mouse_x - 800) / self.slider_width))
        # Use logarithmic scale for better control (0.5x to 200x)
        # log(0.5) ≈ -0.693, log(200) ≈ 5.298
        log_min = math.log(self.slider_min_speed)
        log_max = math.log(self.slider_max_speed)
        log_speed = log_min + slider_pos * (log_max - log_min)
        self.speed_multiplier = math.exp(log_speed)
    
    def update_zoom_from_slider(self, mouse_x):
        """Update zoom level based on slider position"""
        # Zoom slider range: 400 to 700 pixels (left side of UI)
        slider_pos = max(0, min(1, (mouse_x - 400) / 300))
        # Linear scale for zoom (0.1x to 10x)
        self.zoom_level = self.zoom_min + slider_pos * (self.zoom_max - self.zoom_min)
    
    def step(self, turn_action, dt):
        """Step the simulation with a discrete turn action: -1=left, 0=straight, 1=right.
        The aircraft always maintains forward motion; there is no throttle control."""
        previous_coverage = len(self.covered_pixels)
        self.aircraft.apply_control(turn_action, dt)
        self.update_coverage()
        self.elapsed_time += dt
        reward = (len(self.covered_pixels) - previous_coverage) * 0.25
        done = self.elapsed_time >= self.max_endurance
        if done:
            self.elapsed_time = self.max_endurance
        return self.get_observation(), reward, done
    
    def get_observation(self):
        angle_rad = math.radians(self.aircraft.angle)
        x_norm = self.aircraft.x / SCREEN_WIDTH
        y_norm = self.aircraft.y / SCREEN_HEIGHT
        return [x_norm, y_norm, math.cos(angle_rad), math.sin(angle_rad)]
    
    def update_coverage(self):
        """Update covered area"""
        points = self.aircraft.get_sensor_footprint()
        for point in points:
            self.covered_pixels.add(point)
    
    def draw(self):
        """Draw everything"""
        self.screen.fill(BLACK)
        
        # Draw ocean background (gradient effect) - only in the viewable area
        ui_height = 180
        view_height = SCREEN_HEIGHT - ui_height
        
        # Create a view surface for the world
        view_surface = pygame.Surface((SCREEN_WIDTH, view_height))
        view_surface.fill(BLACK)
        
        # Draw ocean background gradient on view surface
        for y in range(view_height):
            color_val = int(10 + y * 0.05)
            pygame.draw.line(view_surface, (0, color_val, color_val), (0, y), (SCREEN_WIDTH, y))
        
        # Draw covered area (transformed to screen coordinates)
        for point in self.covered_pixels:
            screen_x, screen_y = self.world_to_screen(point[0], point[1])
            if 0 <= screen_x < SCREEN_WIDTH and 0 <= screen_y < view_height:
                pygame.draw.circle(view_surface, GREEN, (screen_x, screen_y), max(1, int(self.zoom_level)))
        
        # Draw sensor footprint
        self.draw_sensor_footprint(view_surface)
        
        # Draw aircraft
        self.draw_aircraft(view_surface)
        
        # Draw scale marker
        self.draw_scale_marker(view_surface)
        
        # Blit the view surface to screen
        self.screen.blit(view_surface, (0, 0))
        
        # Draw coordinates (world coordinates)
        coord_text = self.font_small.render(f"Pos: ({self.aircraft.x:.1f}, {self.aircraft.y:.1f})", True, WHITE)
        self.screen.blit(coord_text, (SCREEN_WIDTH - 300, SCREEN_HEIGHT - ui_height - 30))
        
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
            dt = (self.clock.tick(FPS) / 1000.0) * self.speed_multiplier
            
            if not self.paused:
                # self.step(0, dt)
                self.handle_input(dt)
                self.update_coverage()
                self.elapsed_time += dt
                
                # Check if endurance exceeded (10 hours)
                if self.elapsed_time >= self.max_endurance:
                    print(f"Endurance exceeded! Final coverage: {self.calculate_area_nm2():.1f} nm²")
                    self.elapsed_time = self.max_endurance
                    self.running = False
            else:
                # Still handle input when paused (for unpausing, fullscreen toggle, etc.)
                self.handle_input(0)  # Pass 0 dt when paused
            
            self.draw()
        
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    sim = Simulation()
    sim.run()

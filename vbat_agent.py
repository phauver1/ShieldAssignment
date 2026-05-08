import os
from collections import deque
import random
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

from vbat_simulator import Simulation, SensorType

# Enable GPU memory growth if a GPU is available
physical_gpus = tf.config.list_physical_devices("GPU")
if physical_gpus:
    for gpu in physical_gpus:
        tf.config.experimental.set_memory_growth(gpu, True)


def build_q_model(input_shape, action_size):
    model = keras.Sequential([
        layers.Input(shape=input_shape),
        layers.Dense(64, activation="relu"),
        layers.Dense(64, activation="relu"),
        layers.Dense(action_size, activation="linear"),
    ])
    model.compile(optimizer=keras.optimizers.Adam(learning_rate=0.001), loss="mse")
    return model


class VBATEnv:
    def __init__(self, sensor_type=SensorType.SIDE_SCAN, flight_time_seconds=300, dt=1.0):
        self.sensor_type = sensor_type
        self.flight_time_seconds = flight_time_seconds
        self.dt = dt
        # Actions: 0 = turn left, 1 = go straight, 2 = turn right
        self.action_size = 3
        self.sim = Simulation(enable_display=False)
        self.sim.aircraft.sensor_type = self.sensor_type
        self.max_steps = int(self.flight_time_seconds / self.dt)

    def reset(self):
        self.sim = Simulation(enable_display=False)
        self.sim.aircraft.sensor_type = self.sensor_type
        self.sim.elapsed_time = 0.0
        self.sim.covered_pixels.clear()
        self.sim.aircraft.trail.clear()
        self.sim.aircraft.time_seconds = 0.0
        self.last_coverage = len(self.sim.covered_pixels)
        return np.array(self.sim.get_observation(), dtype=np.float32)

    def step(self, action):
        # Agent selects steering only; forward speed is constant.
        turn_action = action - 1
        obs, reward, done = self.sim.step(turn_action, self.dt)
        return np.array(obs, dtype=np.float32), reward, done, {}

    def sample_action(self):
        return random.randrange(self.action_size)


class DQNAgent:
    def __init__(self, state_shape, action_size):
        self.state_shape = state_shape
        self.action_size = action_size
        self.model = build_q_model(state_shape, action_size)
        self.target_model = build_q_model(state_shape, action_size)
        self.update_target_network()
        self.memory = deque(maxlen=10000)
        self.gamma = 0.99
        self.epsilon = 1.0
        self.epsilon_min = 0.05
        self.epsilon_decay = 0.995
        self.batch_size = 64

    def update_target_network(self):
        self.target_model.set_weights(self.model.get_weights())

    def remember(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done))

    def act(self, state):
        if np.random.rand() < self.epsilon:
            return random.randrange(self.action_size)
        q_values = self.model.predict(state[np.newaxis], verbose=0)
        return int(np.argmax(q_values[0]))

    def replay(self):
        if len(self.memory) < self.batch_size:
            return
        batch = random.sample(self.memory, self.batch_size)
        states = np.array([sample[0] for sample in batch], dtype=np.float32)
        next_states = np.array([sample[3] for sample in batch], dtype=np.float32)
        q_values = self.model.predict(states, verbose=0)
        q_next = self.target_model.predict(next_states, verbose=0)

        for i, (_, action, reward, _, done) in enumerate(batch):
            target = reward
            if not done:
                target += self.gamma * np.max(q_next[i])
            q_values[i][action] = target

        self.model.train_on_batch(states, q_values)

        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay


def train_agent(env, agent, episodes=100):
    best_reward = 0.0
    for episode in range(1, episodes + 1):
        state = env.reset()
        total_reward = 0.0
        step = 0
        done = False

        while not done and step < env.max_steps:
            action = agent.act(state)
            next_state, reward, done, _ = env.step(action)
            agent.remember(state, action, reward, next_state, done)
            agent.replay()
            state = next_state
            total_reward += reward
            step += 1

        agent.update_target_network()

        if total_reward > best_reward:
            best_reward = total_reward

        print(f"Episode {episode}/{episodes} - Reward: {total_reward:.2f} nm² - Epsilon: {agent.epsilon:.3f}")

    return agent, best_reward


if __name__ == "__main__":
    env = VBATEnv(sensor_type=SensorType.SIDE_SCAN, flight_time_seconds=300, dt=1.0)
    agent = DQNAgent(state_shape=(4,), action_size=env.action_size)
    trained_agent, best_reward = train_agent(env, agent, episodes=20)
    print(f"Training complete. Best reward: {best_reward:.2f} nm²")

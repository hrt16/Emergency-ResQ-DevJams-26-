"""
Action Engine — the only module allowed to actually send commands back to
the Arduino. Kept separate from the Decision Engine so that actuation
logic (retries, safety interlocks, future action types like LED/relay/
motor/display) can evolve independently of decision logic.
"""

from __future__ import annotations

from arduino.serial_manager import ArduinoSerialManager
from models.arduino_models import ArduinoCommand
from utils.logger import get_logger

logger = get_logger(__name__)


class ActionEngine:
    """Executes physical safety actions via the Arduino serial link."""

    def __init__(self, serial_manager: ArduinoSerialManager):
        self.serial_manager = serial_manager

    async def trigger_alert(self, command: ArduinoCommand) -> bool:
        """Send an alert command (buzzer, and future LED/relay/motor/display)."""
        success = await self.serial_manager.send_command(command)
        if not success:
            logger.error("Failed to deliver alert command to Arduino: {}", command.to_wire_json())
        return success

    async def clear_alert(self) -> bool:
        """Explicitly turn off the buzzer (e.g. after manual incident resolution)."""
        return await self.serial_manager.send_command(ArduinoCommand(buzzer=False, duration=0))

    # ------------------------------------------------------------------
    # Future action types (stubs ready for expansion)
    # ------------------------------------------------------------------

    async def set_led(self, on: bool) -> bool:
        return await self.serial_manager.send_command(ArduinoCommand(led=on))

    async def set_relay(self, on: bool) -> bool:
        return await self.serial_manager.send_command(ArduinoCommand(relay=on))

    async def set_motor_speed(self, speed: int) -> bool:
        return await self.serial_manager.send_command(ArduinoCommand(motor_speed=speed))

    async def show_display_message(self, message: str) -> bool:
        return await self.serial_manager.send_command(ArduinoCommand(display_message=message))

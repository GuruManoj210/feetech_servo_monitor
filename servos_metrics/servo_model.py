"""
This module defines the ServoModel, a Pydantic model representing the attributes of a servo.
"""

from typing import Optional
from enum import Enum
from pydantic import BaseModel

class ServoStatus(str, Enum):
    """
    Enumeration for the status or health of the servo.
    """
    OK = "OK"
    ERROR = "Error"
    WARNING = "Warning"
    OFFLINE = "Offline"

class ServoModel(BaseModel):
    """
    Represents the information and parameters of a servo.

    Attributes:
        id (int): Unique identifier for the servo.
        name (str): Name or label of the servo.
        voltage (float): Current voltage of the servo in volts.
        temperature (float): Current temperature of the servo in degrees Celsius.
        position (float): Current position of the servo in its range of motion.
        velocity (float): Current velocity of the servo in units per second.
        torque (float): Current torque applied by the servo in units of force.
        status (ServoStatus): Status or health of the servo, defined by the ServoStatus enumeration.
        min_position (float): Minimum allowable position for the servo.
        max_position (float): Maximum allowable position for the servo.
        user_min_position (Optional[float]): User-defined minimum position limit for the servo. Defaults to None.
        user_max_position (Optional[float]): User-defined maximum position limit for the servo. Defaults to None.
    """

    id: int
    name: str
    voltage: float
    temperature: float
    position: float
    velocity: float
    torque: float
    status: ServoStatus
    min_position: float
    max_position: float
    user_min_position: Optional[float] = None
    user_max_position: Optional[float] = None

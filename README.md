```bash
docker compose up
```

Create python virtual env in the new terminal.
```bash
python3 -m venv env
```

activate venv 
```bash
source env/bin/activate
```

Install the requirements
```bash
pip install requirements.in
```

Connect Feetech Board and run the following command to generate the animations. And move the arm accroring to your wish.
```bash
python3 servo_amination_recorder.py
```

To play the animations in loop and view the readings in the grafana and prometheius, run the following command.
```bash
python3 servo_animation_player_loop.py
```
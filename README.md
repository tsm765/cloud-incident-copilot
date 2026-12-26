# Cloud Incident Copilot

Cloud Incident Copilot is a small AI-powered incident investigation tool.

It uses a simulated AWS environment stored in SQLite.

The assistant can inspect resources, alarms, metrics, and events.

It can also create incidents when a serious issue is found.

## Normal Environment
![Normal environment](normal.jpg)
## Incident creation in failure environment
![Incident creation](incidencecreation.JPG)

## Features

- Simulated AWS infrastructure
- SQLite database
- Deterministic incident scenarios
- OpenAI tool calling
- Multi-step incident investigation
- Gradio interface
- Incident creation
- Scenario switching

## Simulated Environment

The environment contains:

- 3 EC2 instances
- 1 Application Load Balancer
- 1 Target Group
- CloudWatch-style metrics
- CloudWatch-style alarms
- Operational events

## Scenarios

The app currently supports:

- `NORMAL`
- `BAD_DEPLOYMENT`
- `CPU_SPIKE`
- `INSTANCE_FAILURE`
- `ALB_5XX_SPIKE`

Each scenario creates a different environment state.

The scenarios are deterministic.

This makes testing repeatable.

## How It Works

```text
User
  ↓
Gradio UI
  ↓
OpenAI model
  ↓
Tool calls
  ↓
Python functions
  ↓
SQLite database
```

The model decides which tools to use.

It can inspect several data sources before giving a diagnosis.

Available Tools

The assistant can:

List infrastructure resources
Check EC2 instance health
Read recent metrics
Read active alarms
Read operational events
Create incidents
Project Structure
cloud-incident-copilot/
│
├── app.py
├── agent.py
├── tools.py
├── database.py
├── scenarios.py
│
├── data/
│
├── notebooks/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
Setup

Install the dependencies:

pip install -r requirements.txt

Create a .env file.

Add your OpenAI API key:

OPENAI_API_KEY=your_api_key_here
Run

Start the application:

python app.py

The Gradio interface will open in your browser.

Example Prompts

Try:

Investigate the current environment.
Why is the application slow?
What happened shortly before the failure?
Create an incident if you identify a significant problem.
Notes

The AWS environment is simulated.

No live AWS resources are required.

This keeps the project simple and inexpensive.

Future Improvements
Duplicate incident detection
More incident scenarios
Clear severity rules
Better dashboard visuals
Optional live AWS integration with Boto3

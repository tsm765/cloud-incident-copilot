import gradio as gr
import scenarios 
from agent import run_copilot_chat

from database import (
    list_resources,
    get_active_alarms,
    list_incidents,
)

from scenarios import load_scenario

def get_environment_summary():

    resources = list_resources()
    alarms = get_active_alarms()
    incidents = list_incidents()

    healthy_ec2 = 0
    unhealthy_ec2 = 0

    for resource in resources:
        if resource["resource_type"] == "EC2":

            if resource["health"] == "healthy":
                healthy_ec2 += 1

            else:
                unhealthy_ec2 += 1

    open_incidents = [
        incident
        for incident in incidents
        if incident["status"] == "OPEN"
    ]

    summary = f"""
### Environment Status

**EC2 Instances**
- Healthy: {healthy_ec2}
- Unhealthy: {unhealthy_ec2}

**Monitoring**
- Active alarms: {len(alarms)}

**Incident Management**
- Open incidents: {len(open_incidents)}
"""

    return summary

def get_alarm_summary():

    alarms = get_active_alarms()

    if not alarms:
        return "### Active Alarms\n\nNo active alarms."

    text = "### Active Alarms\n\n"

    for alarm in alarms:
        text += (
            f"- **{alarm['alarm_name']}** "
            f"({alarm['resource_id']})\n"
        )

    return text

def get_incident_summary():

    incidents = list_incidents()

    if not incidents:
        return "### Incidents\n\nNo incidents recorded."

    text = "### Incidents\n\n"

    for incident in incidents:
        text += (
            f"- **#{incident['incident_id']} "
            f"{incident['title']}**  \n"
            f"  {incident['severity']} | "
            f"{incident['status']}\n"
        )

    return text

def chat(message, history):

    reply = run_copilot_chat(
        message,
        history
    )

    return reply

def add_user_message(message, history):

    history = history + [
        {
            "role": "user",
            "content": message
        }
    ]

    return "", history

def generate_response(history):

    user_message = history[-1]["content"]

    previous_history = history[:-1]

    reply = run_copilot_chat(
        user_message,
        previous_history
    )

    history = history + [
        {
            "role": "assistant",
            "content": reply
        }
    ]

    return (
        history,
        get_environment_summary(),
        get_alarm_summary(),
        get_incident_summary()
    )

def change_scenario(scenario):

    scenarios.load_scenario(scenario)

    return (
        [],
        get_environment_summary(),
        get_alarm_summary(),
        get_incident_summary()
    )

load_scenario("NORMAL")

with gr.Blocks(title="Cloud Incident Copilot") as ui:

    gr.Markdown(
        """
        # ☁️ Cloud Incident Copilot

        Investigate incidents in a simulated AWS environment using
        AI-powered tool calling and operational telemetry.
        """
    )

    scenario_selector = gr.Dropdown(
        choices=[
            "NORMAL",
            "BAD_DEPLOYMENT",
            "CPU_SPIKE",
            "INSTANCE_FAILURE",
            "ALB_5XX_SPIKE"
        ],
        value="NORMAL",
        label="Simulation Scenario"
    )

    with gr.Row():

        with gr.Column(scale=3):

            chatbot = gr.Chatbot(
                type="messages",
                height=500
            )

            message = gr.Textbox(
                label="Ask CloudOps Copilot",
                placeholder="Example: Investigate the current environment..."
            )

        with gr.Column(scale=2):

            environment_output = gr.Markdown(
                get_environment_summary()
            )

            alarms_output = gr.Markdown(
                get_alarm_summary()
            )

            incidents_output = gr.Markdown(
                get_incident_summary()
            )

    gr.Examples(
        examples=[
            "Investigate the current environment.",
            "Why is the application slow?",
            "Which resource appears to be causing the problem?",
            "What happened shortly before the failure?",
            "Create an incident if you identify a significant problem."
        ],
        inputs=message
    )

    message.submit(
        add_user_message,
        inputs=[message, chatbot],
        outputs=[message, chatbot]
    ).then(
        generate_response,
        inputs=[chatbot],
        outputs=[
            chatbot,
            environment_output,
            alarms_output,
            incidents_output
        ]
    )

    scenario_selector.change(
        change_scenario,
        inputs=scenario_selector,
        outputs=[
            chatbot,
            environment_output,
            alarms_output,
            incidents_output
        ]
    )


if __name__ == "__main__":
    ui.launch(inbrowser=True)


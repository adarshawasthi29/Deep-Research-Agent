import os
import gradio as gr
from dotenv import load_dotenv
import asyncio

# Import the new deep research logic
from research_agent import deep_research, ResearchReport

# Load environment variables
load_dotenv()

# Modern 3-dot pulsing "thinking" animation
THINKING_HTML = """<img src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24' viewBox='0 0 24 24' fill='%23888888'%3E%3Ccircle cx='4' cy='12' r='2.5' opacity='0.3'%3E%3Canimate attributeName='opacity' values='0.3;1;0.3' dur='1s' begin='0s' repeatCount='indefinite'/%3E%3C/circle%3E%3Ccircle cx='12' cy='12' r='2.5' opacity='0.3'%3E%3Canimate attributeName='opacity' values='0.3;1;0.3' dur='1s' begin='0.2s' repeatCount='indefinite'/%3E%3C/circle%3E%3Ccircle cx='20' cy='12' r='2.5' opacity='0.3'%3E%3Canimate attributeName='opacity' values='0.3;1;0.3' dur='1s' begin='0.4s' repeatCount='indefinite'/%3E%3C/circle%3E%3C/svg%3E" alt="processing..." style="width: 32px !important; height: 32px !important; display: inline-block !important; vertical-align: middle !important; margin-right: 8px !important; border: none !important; background: transparent !important;">"""

async def interact(user_message, history):
    """
    Handle user interaction for Deep Research.
    """
    if not user_message:
        yield history, "Hi"
        return

    # Append user message to Gradio history
    history = history or []
    history.append({"role": "user", "content": user_message})
    
    # Yield initial state
    yield history, ""

    # Call the deep_research generator
    # It yields status strings (progress updates) and finally a ResearchReport object
    async for update in deep_research(user_message):
        if isinstance(update, str):
            # It's a status update
            # We can show this as a temporary system message or just log it
            # For a chat interface, we can append a system message that updates
            if history[-1]["role"] != "assistant":
                history.append({"role": "assistant", "content": update})
            else:
                history[-1]["content"] = f"{THINKING_HTML} **{update}**"
            yield history, ""
            
        elif isinstance(update, ResearchReport):
            # Final report
            report_md = f"# Research Report: {user_message}\n\n"
            report_md += f"## Executive Summary\n{update.executive_summary}\n\n"
            
            for section in update.sections:
                report_md += f"### {section.title}\n{section.content}\n\n"
                if section.sources:
                    report_md += "**Sources:**\n" + "\n".join([f"- {s}" for s in section.sources]) + "\n\n"
            
            report_md += f"## Risks & Uncertainties\n{update.risks_uncertainties}\n\n"
            report_md += "## What to Watch Next\n" + "\n".join([f"- {item}" for item in update.what_to_watch_next])
            
            # Replace the last status message with the final report
            history[-1]["content"] = report_md
            yield history, ""

# Create the Gradio Interface
with gr.Blocks() as demo:
    gr.Markdown("# Pydantic AI Deep Research Agent")
    gr.Markdown("Enter a stock ticker (e.g., NVDA) or a research topic to generate a detailed report.")
    
    chatbot = gr.Chatbot(label="Agent", height=500)
    msg = gr.Textbox(placeholder="Enter ticker or topic...", label="Research Query")
    
    # Submit handler
    msg.submit(
        interact,
        inputs=[msg, chatbot],
        outputs=[chatbot, msg]
    )

if __name__ == "__main__":
    demo.queue().launch()

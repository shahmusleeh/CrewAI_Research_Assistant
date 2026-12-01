# CrewAI Web Research Brief Generator

## 1. Project Overview

The CrewAI Web Research Brief Generator is an AI-powered research assistant that accepts any research topic from a user, searches the internet for relevant information, and generates a concise, well-structured research brief.

The application uses the CrewAI framework to coordinate a single AI research agent and a single research task. It uses Google Gemini as the Large Language Model (LLM) and SerperDevTool to retrieve live information from the web.

The generated research brief presents key findings, supporting facts, relevant data, source URLs, and a brief conclusion.

## 2. Key Features

- Accepts any research topic as user input.
- Performs live web searches using SerperDevTool.
- Uses CrewAI to manage the research agent and task.
- Uses Google Gemini for information analysis and synthesis.
- Prioritizes credible sources, including research institutions, universities, government agencies, and reputable organizations.
- Generates concise and structured research briefs.
- Includes source URLs to support findings.
- Allows users to download the generated research brief in Markdown format.
- Provides a simple and user-friendly Streamlit interface.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| CrewAI | AI agent and task orchestration |
| Google Gemini | Large Language Model |
| SerperDevTool | Live web search |
| Streamlit | Web application interface |
| GitHub | Source code management |
| Streamlit Community Cloud | Application deployment |

## 4. CrewAI Architecture

The application uses one agent and one task.

**Agent: Web Researcher and Research Brief Analyst**

- Role: Conduct web-based research and analyze retrieved information.
- Goal: Identify relevant and credible information and prepare a well-structured research brief.
- Backstory: An experienced research analyst who prioritizes reliable sources, verifies claims, and avoids unsupported information.
- Tools: SerperDevTool.
- LLM: Google Gemini.

**Task: Research and Prepare a Brief**

The task instructs the agent to research the user-provided topic, review retrieved information, identify key findings, collect supporting facts and data, and prepare the final research brief.

The topic is supplied at runtime through CrewAI:

`crew.kickoff(inputs={"topic": topic})`

## 5. Research Brief Output Format

Each generated research brief follows this structure:

1. **Title:** A clear and relevant research title.
2. **Overview:** A short introduction explaining the topic and its importance.
3. **Key Findings:** Four to seven evidence-based findings presented as bullet points.
4. **Supporting Facts and Data:** Relevant statistics, dates, comparisons, examples, and research findings.
5. **Sources:** Source titles, organizations, publication dates where available, and URLs.
6. **Conclusion:** A concise and balanced conclusion based on the retrieved evidence.

## 6. Project Structure

The GitHub repository should contain the following files:

```text
CrewAI_Web_Research_Brief/
│
├── app.py
├── requirements.txt
├── README.md
└── .gitignore
```

## 7. Installation and Requirements

The application requires Python 3.11 or 3.12 and the dependencies listed in `requirements.txt`.

Install the required packages using:

```bash
pip install -r requirements.txt
```

## 8. API Configuration

The application requires two API keys:

**Google Gemini API**
- Used for language generation and research synthesis.
- Obtain an API key from: https://aistudio.google.com/apikey

**Serper API**
- Used for live web searches.
- Obtain an API key from: https://serper.dev/

Never hard-code API keys in the application source code or upload them to a public GitHub repository.

## 9. Running the Application Locally

After installing the dependencies and configuring the API keys, run:

```bash
streamlit run app.py
```

The application will open in your web browser, usually at:

`http://localhost:8501`

Enter a research topic and click **Generate Research Brief** to start the research process.

## 10. Deployment on Streamlit Community Cloud

Follow these steps to deploy the application:

1. Create a GitHub repository.
2. Upload `app.py`, `requirements.txt`, `README.md`, and `.gitignore`.
3. Open https://share.streamlit.io/
4. Sign in using your GitHub account.
5. Select **Create App**.
6. Choose your GitHub repository and branch.
7. Set the main file path to `app.py`.
8. Open the application's Settings and select **Secrets**.
9. Add the following configuration:

```toml
GEMINI_API_KEY = "your_gemini_api_key"
SERPER_API_KEY = "your_serper_api_key"
GEMINI_MODEL = "gemini/gemini-3.8-flash"
```

10. Save the configuration and deploy the application.

Use a Gemini model that is currently available to your API key. The model shown above is an example configuration and may need to be changed if the service is unavailable.

## 11. Expected Output

The application produces a research brief that includes:

- A clear research title and overview.
- Relevant and organized key findings.
- Supporting facts and evidence.
- References and source URLs.
- A concise conclusion.

Users can download the generated brief for further reading, review, and research.

## 12. Limitations

- Research quality depends on the relevance and reliability of retrieved web results.
- Search snippets may not contain the full content of the original webpages.
- Some websites may restrict access or provide incomplete information.
- Gemini and Serper availability depends on API quotas, account access, and service availability.
- Generated facts and references should be checked against their original sources, especially for academic or high-stakes research.

## 13. Security and Responsible Use

- Keep API keys private.
- Use Streamlit Secrets for hosted deployment.
- Do not commit `.env` files or credentials to GitHub.
- Verify important findings using original publications and official sources.
- Do not treat AI-generated research as a substitute for independent academic verification.

## 14. Conclusion

The CrewAI Web Research Brief Generator demonstrates how AI agents, web-search tools, and large language models can work together to automate preliminary research.

By combining CrewAI, Gemini, and SerperDevTool with Streamlit, the application provides an accessible way to explore research topics and generate organized, source-linked research briefs.

import os, sys, time, requests
from pathlib import Path
from google import genai
from crewai import Agent, Crew, LLM, Process, Task
from crewai_tools import SerperDevTool

def safe_error(exc):
    message = str(exc)
    for key in ('GEMINI_API_KEY', 'SERPER_API_KEY'):
        value = os.environ.get(key)
        if value: message = message.replace(value, '[REDACTED]')
    return message[:500]

# This function creates exactly ONE agent and exactly ONE task.

def create_research_crew(model):
    # CrewAI's SerperDevTool reads SERPER_API_KEY from the environment.
    search_tool = SerperDevTool(n_results=8)

    llm = LLM(
        model=f"gemini/{model}",
        api_key=os.environ["GEMINI_API_KEY"],
        temperature=0.2,
    )

    researcher = Agent(
        role="Web Researcher and Research Brief Analyst",
        goal=(
            "Research the user's topic using live web search, identify credible "
            "evidence, and prepare a concise, accurate research brief with "
            "traceable source URLs."
        ),
        backstory=(
            "You are an experienced research analyst skilled at finding, "
            "cross-checking, and synthesizing information from credible web "
            "sources. You prioritize primary sources, government agencies, "
            "universities, peer-reviewed research, and reputable organizations. "
            "You distinguish verified facts from estimates and opinions, and "
            "you never fabricate statistics or citations."
        ),
        llm=llm,
        tools=[search_tool],
        verbose=False,
        allow_delegation=False,
        max_iter=6,
    )

    research_task = Task(
        description="""
Research the following topic using the available live web-search tool:

TOPIC: {topic}

Research instructions:
1. Search for relevant, credible, and reasonably current information.
2. Use multiple independent sources where possible.
3. Prefer primary sources such as official reports, government agencies,
   universities, peer-reviewed studies, and recognized institutions.
4. Check names, dates, figures, and claims against the retrieved results.
5. Include source URLs exactly as returned by the search tool. Never invent
   or guess URLs.
6. Distinguish established findings from estimates, opinions, and interpretation.
7. If sources conflict or evidence is limited, explain the limitation.
8. Do not claim to have read a full webpage if only a search result or snippet
   was available.

Write a concise, well-organized Markdown research brief using this structure:

# [Clear research title]

## 1. Overview
A short explanation of the topic and why it matters.

## 2. Key findings
Provide 4–7 concise, evidence-based bullet points.

## 3. Supporting facts and data
Present relevant figures, dates, comparisons, examples, or research findings.
Explain what each statistic measures and identify its source. Do not include
unsupported numerical claims.

## 4. Sources
List the source title or organization, publication date if available, and
the full URL exactly as returned by web search. Include at least three useful
sources if the search results permit. Do not fabricate citations.

## 5. Conclusion
Provide a brief, balanced conclusion based on the evidence reviewed.

Writing requirements:
- Be concise, clear, neutral, and non-repetitive.
- Explain specialist terms briefly.
- Separate evidence from interpretation.
- State when a requested detail could not be verified.
""",
        expected_output=(
            "A concise Markdown research brief with a title, short overview, "
            "4–7 evidence-based key findings, supporting facts and data, source "
            "URLs, and a brief conclusion. Sources must come from actual "
            "web-search results; no invented facts or URLs."
        ),
        agent=researcher,
    )

    crew = Crew(
        agents=[researcher],
        tasks=[research_task],
        process=Process.sequential,
        verbose=False,
    )
    return crew


print("Research crew function created.")


def main():
    topic, output = sys.argv[1:3]
    response = requests.post('https://google.serper.dev/search', headers={'X-API-KEY': os.environ['SERPER_API_KEY']}, json={'q': 'computer science ACM', 'num': 1}, timeout=30)
    if response.status_code != 200 or not response.json().get('organic'):
        raise RuntimeError(f'Serper test failed (HTTP {response.status_code}); check key and quota.')
    print('Serper search OK.', flush=True)
    client = genai.Client(api_key=os.environ['GEMINI_API_KEY'])
    candidates = ['gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-3.5-flash', 'gemini-3.6-flash', 'gemini-3.7-flash', 'gemini-3.8-flash', 'gemini-flash-latest']
    try:
        available = {m.name.split('/')[-1] for m in client.models.list() if 'generateContent' in (m.supported_actions or [])}
    except Exception:
        available = set()
    for model in candidates:
        if available and model not in available: continue
        print('Testing', model, flush=True)
        try:
            response = client.models.generate_content(model=model, contents='Reply with OK.')
            if not response.text: continue
            print('Running research with', model, flush=True)
            # Separate Python process has no running notebook event loop.
            result = create_research_crew(model).kickoff(inputs={'topic': topic})
            brief = str(result).strip()
            if not brief or 'http' not in brief:
                raise RuntimeError('No source-linked brief returned.')
            Path(output).write_text(brief, encoding='utf-8')
            print('Research completed.', flush=True)
            return
        except Exception as exc:
            print('Attempt failed:', safe_error(exc), flush=True)
            if getattr(exc, 'code', None) in (401, 403):
                raise RuntimeError('Gemini authentication or permission failed.') from None
            time.sleep(1)
    raise RuntimeError('No model completed research. Check provider quota, availability and tool compatibility.')

if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print('ERROR:', safe_error(exc), file=sys.stderr)
        sys.exit(1)

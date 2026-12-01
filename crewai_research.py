import os, sys, time, requests
import json
import subprocess
import tempfile
import streamlit as st
from pathlib import Path
from google import genai
from crewai import Agent, Crew, LLM, Process, Task
from crewai_tools import SerperDevTool

def safe_error(exc):
    message = str(exc)
    for key in ('GEMINI_API_KEY', 'SERPER_API_KEY'):
        value = os.environ.get(key)
        if value: message = message.replace(value, '[REDACTED]')
    return message[:2000]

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



def run_research(topic):
    response = requests.post('https://google.serper.dev/search', headers={'X-API-KEY': os.environ['SERPER_API_KEY']}, json={'q': topic, 'num': 1}, timeout=30)
    if response.status_code != 200:
        raise RuntimeError(f'Serper test failed (HTTP {response.status_code}); check key and quota.')
    if not response.json().get('organic'):
        raise RuntimeError('Serper returned no organic search results. Try a different topic.')
    client = genai.Client(api_key=os.environ['GEMINI_API_KEY'])
    preferred = os.getenv('GEMINI_MODEL', '').split('/')[-1]
    candidates = list(dict.fromkeys(filter(None, [preferred, 'gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-3.5-flash', 'gemini-3.6-flash', 'gemini-3.7-flash', 'gemini-3.8-flash', 'gemini-flash-latest'])))
    errors = []
    for model in candidates:
        try:
            response = client.models.generate_content(model=model, contents='Reply with OK.')
            if not response.text:
                raise RuntimeError('Empty model response.')
            result = create_research_crew(model).kickoff(inputs={'topic': topic})
            brief = str(result).strip()
            if not brief or 'http' not in brief:
                raise RuntimeError('No source-linked brief returned.')
            return {'brief': brief, 'model': model}
        except Exception as exc:
            errors.append(f'{model}: {safe_error(exc)}')
            if getattr(exc, 'code', None) in (401, 403):
                break
    raise RuntimeError('No model completed research. ' + ' | '.join(errors))


def get_setting(name):
    try:
        value = st.secrets.get(name, '')
        if value:
            return str(value).strip()
    except Exception:
        pass
    return os.getenv(name, '').strip()


def worker():
    # Worker is invoked only with an explicit flag; no CLI args needed for UI.
    request = json.loads(sys.stdin.read())
    try:
        result = run_research(request['topic'])
    except Exception as exc:
        result = {'error': safe_error(exc)}
    Path(request['output']).write_text(json.dumps(result), encoding='utf-8')


def streamlit_app():
    st.set_page_config(page_title='CrewAI Research Assistant', page_icon='🔎')
    st.title('CrewAI Web Research Assistant')
    st.caption('One researcher agent · One task · Live web search')
    topic = st.text_area('Enter your research topic', placeholder='Example: Computer science and artificial intelligence')
    if st.button('Generate research brief', type='primary'):
        st.session_state.pop('research_result', None)
        if not topic.strip():
            st.warning('Please enter a research topic.')
            return
        env = os.environ.copy()
        for name in ('GEMINI_API_KEY', 'SERPER_API_KEY', 'GEMINI_MODEL'):
            value = get_setting(name)
            if value:
                env[name] = value
            elif name != 'GEMINI_MODEL':
                st.error(f'Add {name} in Streamlit Settings → Secrets.')
                return
        env['CREWAI_TRACING_ENABLED'] = 'false'
        with st.spinner('Searching the web and preparing your brief...'):
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    output = Path(tmp) / 'result.json'
                    process = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--research-worker'], input=json.dumps({'topic': topic.strip(), 'output': str(output)}), text=True, capture_output=True, env=env, timeout=300)
                    if not output.exists():
                        raise RuntimeError('Research worker stopped before returning a result. Check server resources and API settings.')
                    result = json.loads(output.read_text(encoding='utf-8'))
                if 'error' in result:
                    st.error(result['error'])
                else:
                    st.session_state['research_result'] = result
            except subprocess.TimeoutExpired:
                st.error('Research timed out. Try a narrower topic or a different available model.')
            except Exception as exc:
                st.error(safe_error(exc))
    if 'research_result' in st.session_state:
        result = st.session_state['research_result']
        st.caption('Model: ' + result['model'])
        st.markdown(result['brief'])
        st.download_button('Download research brief', result['brief'], file_name='research_brief.md', mime='text/markdown')


if __name__ == '__main__':
    if '--research-worker' in sys.argv[1:]:
        worker()
    else:
        streamlit_app()

# AI Usage Disclosure — AccidentLens BD

**Developer:** Shah Aymaan Ibtihal
**Project:** Ostad AI Engineering Capstone (Module 28), December 2026

## 1. Tools used

| Tool | Purpose |
|---|---|
| ChatGPT (OpenAI) | Development guidance, discussion of alternative approaches, Python code examples and implementation drafts, debugging, test design and documentation assistance. |
| Google Gemini (`gemini-3.5-flash-lite`) | Application-integrated extraction of structured accident information from Bengali and English text and report images. |
| Tavily | Application-integrated retrieval of candidate news reports. |

The supervised record-linkage model and TF-IDF-based HFACS suggestions use scikit-learn. They are application components, rather than coding assistants.

## 2. How AI assisted my development

I used ChatGPT as a technical guide and coding assistant throughout the project. It helped me translate my transportation safety research objectives into software requirements, understand Python implementation approaches, prepare and revise code, investigate errors and organize testing and documentation. Some implementation scripts and code sections, including feature patches and automated tests, were generated with its assistance and integrated into the project. I worked through the development process incrementally rather than treating the generated code as a finished, verified application.

Gemini and Tavily serve specific functions within AccidentLens BD. Their outputs are not treated as verified accident investigation findings. Researchers must screen the sources, review extracted information and confirm registration and linkage decisions.


## 3. My contribution

I defined the research problem, functional requirements, accident data structure, methodological approach and research workflow based on my background in transportation safety. I made decisions regarding model selection, missing information, human verification, HFACS assessment and application functionality. I also carried out the incremental integration, testing, Git version control, Docker configuration and cloud deployment with technical assistance where necessary.

## 4. Verification of AI-assisted work

I checked the application through model evaluation, baseline comparisons, API testing, browser-based testing, Docker integration, authentication checks, automated CI testing and load testing. I also compared extracted information against original accident reports and identified limitations requiring human correction.

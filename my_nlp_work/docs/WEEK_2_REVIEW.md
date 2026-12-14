# WEEK 2 – NLP DISRUPTION EVENT GENERATION AND ENTITY ANALYSIS

During Week 2, I focused on converting historical supply chain disruption news into structured event data for further graph modelling.

### Work Completed

- Reviewed five historical supply chain disruption news articles.
- Analysed article titles, descriptions, publication dates, locations, ports and company information.
- Developed the Python script `generate_events.py` to generate structured disruption events.
- Created `disruption_events.json` containing the extracted event information.
- Generated unique event IDs using the format `DISRUPTION_NEWS001`, `DISRUPTION_NEWS002`, etc.
- Extracted explicit entities, including minerals, countries, ports or facilities, and companies or organisations.
- Added supporting evidence to maintain traceability to source article information.
- Classified country impact status as `affected`, `mentioned_only` or `uncertain`.
- Added impact evidence, impact notes and relationship eligibility fields.
- Included entity verification status to identify information requiring further confirmation.
- Avoided creating unsupported mineral and company relationships.
- Preserved NLP confidence and disruption severity as null where validated scores were unavailable.
- Performed structural validation of generated event data.
- Organised processed NLP outputs and managed implementation changes through GitHub.

### Outcome

Successfully developed the initial NLP disruption event generation pipeline. The output contained structured events, extracted entities, supporting evidence and country impact information, establishing the foundation for graph integration.
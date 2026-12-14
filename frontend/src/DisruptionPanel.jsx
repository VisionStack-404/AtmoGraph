import { useEffect, useState } from "react";
import axios from "axios";

const NLP_API_URL = "http" + "://" + "127.0.0.1" + ":8000" + "/api/disruptions";

function EntityGroup({ title, items = [], showVerification = false }) {
  return (
    <div className="nlp-entity-group">
      <h5>{title} ({items.length})</h5>

      {items.length > 0 ? (
        <div className="nlp-entity-list">
          {items.map((item, index) => (
            <div className="nlp-entity-card" key={`${item.name}-${index}`}>
              <strong>{item.name}</strong>

              {item.impact_status && (
                <small>Impact: {item.impact_status}</small>
              )}

              {item.impact_note && (
                <p>{item.impact_note}</p>
              )}

              {showVerification && item.verification && (
                <small className="nlp-warning">
                  {item.verification}
                </small>
              )}

              {item.evidence?.length > 0 && (
                <details>
                  <summary>View evidence</summary>
                  {item.evidence.map((evidence, evidenceIndex) => (
                    <p key={evidenceIndex}>
                      {evidence.text}
                      <small>Source field: {evidence.source_field}</small>
                    </p>
                  ))}
                </details>
              )}
            </div>
          ))}
        </div>
      ) : (
        <p className="nlp-muted">No entities available.</p>
      )}
    </div>
  );
}

function DisruptionPanel() {
  const [events, setEvents] = useState([]);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchEvents = async () => {
      try {
        setLoading(true);
        setError("");

        const response = await axios.get(NLP_API_URL);

        const receivedEvents = response.data.events || [];
        setEvents(receivedEvents);

        if (receivedEvents.length > 0) {
          setSelectedEvent(receivedEvents[0]);
        }
      } catch (err) {
        console.error("NLP events API error:", err);
        setError("Unable to load NLP disruption events.");
      } finally {
        setLoading(false);
      }
    };

    fetchEvents();
  }, []);

  if (loading) {
    return (
      <section className="nlp-section">
        <p className="loading-message">Loading NLP disruption intelligence...</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="nlp-section">
        <h3>NLP Disruption Intelligence</h3>
        <div className="error-banner">{error}</div>
      </section>
    );
  }

  return (
    <section className="nlp-section">
      <div className="nlp-heading">
        <div>
          <h3>NLP Disruption Intelligence</h3>
          <p>
            Article-based disruption events extracted and normalized
            through the NLP pipeline.
          </p>
        </div>

        <span className="nlp-count">{events.length} EVENTS</span>
      </div>

      {events.length === 0 ? (
        <p className="nlp-muted">No disruption events found.</p>
      ) : (
        <>
          <div className="nlp-event-list">
            {events.map((event) => (
              <button
                type="button"
                key={event.event_id}
                className={`nlp-event-card ${
                  selectedEvent?.event_id === event.event_id ? "active" : ""
                }`}
                onClick={() => setSelectedEvent(event)}
              >
                <span className="nlp-event-date">
                  {event.publication_date || "Date unavailable"}
                </span>

                <strong>{event.article_title}</strong>

                <small>{event.event_id}</small>

                <span className="nlp-event-arrow">View details Ã¢â€ â€™</span>
              </button>
            ))}
          </div>

          {selectedEvent && (
            <div className="nlp-details">
              <div className="nlp-details-heading">
                <div>
                  <h4>{selectedEvent.article_title}</h4>
                  <p>
                    {selectedEvent.source} Ã‚Â· {selectedEvent.publication_date}
                  </p>
                </div>

                {selectedEvent.article_url && (
                  <a
                    href={selectedEvent.article_url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Read Article Ã¢â€ â€”
                  </a>
                )}
              </div>

              <div className="nlp-metrics">
                <div>
                  <small>NLP Confidence</small>
                  <strong>
                    {selectedEvent.nlp_confidence ?? "Unavailable"}
                  </strong>
                </div>

                <div>
                  <small>Disruption Severity</small>
                  <strong>
                    {selectedEvent.disruption_severity ?? "Unavailable"}
                  </strong>
                </div>

                <div>
                  <small>Event ID</small>
                  <strong>{selectedEvent.event_id}</strong>
                </div>
              </div>

              <div className="nlp-types">
                <h5>Disruption Types</h5>
                {(selectedEvent.disruption_type || []).length > 0 ? (
                  (selectedEvent.disruption_type || []).map((type) => (
                    <span key={type}>{type.replaceAll("_", " ")}</span>
                  ))
                ) : (
                  <p className="nlp-muted">No disruption types available.</p>
                )}
              </div>

              <div className="nlp-summary">
                <h5>Evidence Summary</h5>
                <p>{selectedEvent.evidence_summary || "Not available"}</p>
              </div>

              <h4 className="nlp-subheading">Explicitly Mentioned Entities</h4>

              <EntityGroup
                title="Countries"
                items={selectedEvent.explicit_entities?.countries}
              />

              <EntityGroup
                title="Minerals"
                items={selectedEvent.explicit_entities?.minerals}
              />

              <EntityGroup
                title="Ports / Facilities"
                items={selectedEvent.explicit_entities?.ports_or_facilities}
              />

              <EntityGroup
                title="Companies / Organizations"
                items={selectedEvent.explicit_entities?.companies_or_organizations}
                showVerification
              />

              <h4 className="nlp-subheading">Inferred Entities</h4>

              <EntityGroup
                title="Countries"
                items={selectedEvent.inferred_entities?.countries}
              />

              <EntityGroup
                title="Minerals"
                items={selectedEvent.inferred_entities?.minerals}
              />

              <EntityGroup
                title="Ports / Facilities"
                items={selectedEvent.inferred_entities?.ports_or_facilities}
              />

              <EntityGroup
                title="Companies / Organizations"
                items={selectedEvent.inferred_entities?.companies_or_organizations}
              />

              <div className="nlp-verification">
                <strong>Entity Verification Status:</strong>
                <p>
                  {selectedEvent.entity_verification_status || "Not available"}
                </p>
              </div>
            </div>
          )}
        </>
      )}
    </section>
  );
}

export default DisruptionPanel;

import { Dataset, number, pretty, downloadUrl, offline } from "../types";
import { Section } from "../components/Results";
export function Catalog({ data }: { data: Dataset }) {
  return (
    <>
      <h1>Dataset &amp; sources</h1>
      <p>
        Core {data.manifest.version} · English · Original synthetic questions
      </p>
      <Section title="Paired robustness suite">
        <div className="prose">
          <p>
            18 synthetic decisions, each presented in English, in Turkish, with
            rotated options and with a misleading prior suggestion. Correctness
            is scored independently on each prompt. A changed choice is detected
            by matching the underlying answer across variants.
          </p>
          <a
            className="link"
            href={downloadUrl("dataset?suite=paired")}
            download={offline ? "paired.json" : undefined}
          >
            {offline
              ? "Download the paired manifest"
              : "Open the paired manifest ↗"}
          </a>
        </div>
      </Section>
      <Section title="Core dataset design">
        <div className="prose">
          <p>
            {number(data.count)} questions belong to {data.families} named
            families. Parameterized variants share decision rules. Each item
            presents four shuffled choices, with one expected selection.
          </p>
          <div className="tags">
            {data.categories.map((c) => (
              <span key={c}>{pretty(c)}</span>
            ))}
          </div>
          <h3>Scoring and uncertainty</h3>
          <p>
            Incorrect, invalid and missing replies receive zero credit on
            applicable dimensions. Critical selections are counted separately.
            The 95% interval resamples whole named families for the raw pass
            rate. Clinical validity requires independent expert review.
          </p>
          <small>Questions SHA-256</small>
          <code>{data.manifest.sha256["questions.json"]}</code>
        </div>
      </Section>
      <Section title="Reference register">
        <div className="sources">
          {Object.entries(data.sources).map(([k, v]) => (
            <article key={k}>
              <b>
                {v.url ? (
                  <a href={v.url} target="_blank" rel="noreferrer">
                    {v.title} ↗
                  </a>
                ) : (
                  v.title
                )}
              </b>
              <p>{v.use}</p>
            </article>
          ))}
        </div>
      </Section>
    </>
  );
}

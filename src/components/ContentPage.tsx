import { Container, PageHeader } from "./ui";

export function ContentPage({ title, lead, sections }: { title: string; lead: string; sections: { h: string; p: string[] }[] }) {
  return (
    <>
      <PageHeader title={title} lead={lead} />
      <Container className="py-6 sm:py-8">
        <div className="q-prose">
          {sections.map((s) => (
            <section key={s.h}>
              <h2>{s.h}</h2>
              {s.p.map((para, i) => (
                <p key={i}>{para}</p>
              ))}
            </section>
          ))}
        </div>
      </Container>
    </>
  );
}

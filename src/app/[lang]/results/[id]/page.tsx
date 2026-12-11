import type { Metadata } from "next";
import { Suspense } from "react";
import { ResultPage } from "@/components/CasesViews";
import { Container, PageSkeleton } from "@/components/ui";

export const metadata: Metadata = { title: "Result", robots: { index: false, follow: false } };

// The result id is read on the client (useParams); the page shell stays static.
export default function ResultRoute() {
  return (
    <Suspense
      fallback={
        <Container className="py-10">
          <PageSkeleton />
        </Container>
      }
    >
      <ResultPage />
    </Suspense>
  );
}

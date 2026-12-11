import type { Metadata } from "next";
import { Suspense } from "react";
import { CaseDetail } from "@/components/CasesViews";
import { Container, PageSkeleton } from "@/components/ui";
import { toolNames } from "@/lib/names";

export const metadata: Metadata = { title: "Case", robots: { index: false, follow: false } };

// The case id is read on the client (useParams); the page shell stays static.
export default function CasePage() {
  return (
    <Suspense
      fallback={
        <Container className="py-10">
          <PageSkeleton />
        </Container>
      }
    >
      <CaseDetail names={toolNames} />
    </Suspense>
  );
}

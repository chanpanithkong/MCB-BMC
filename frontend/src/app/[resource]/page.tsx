import { Suspense } from "react";
import { notFound } from "next/navigation";
import { ResourceScreen } from "@/components/resource/screen";
import { RESOURCES } from "@/lib/resources";

/** One page for each of the resources of the SRS: /users, /policy-versions, /batches ... */
export function generateStaticParams() {
  return Object.keys(RESOURCES).map((resource) => ({ resource }));
}

export const dynamicParams = false;

export async function generateMetadata({ params }: { params: Promise<{ resource: string }> }) {
  return { title: RESOURCES[(await params).resource]?.title };
}

export default async function ResourcePage({ params }: { params: Promise<{ resource: string }> }) {
  const { resource } = await params;
  if (!(resource in RESOURCES)) notFound();
  return (
    <Suspense>
      <ResourceScreen key={resource} path={resource} />
    </Suspense>
  );
}

import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { auth } from "../../../../auth";
import { listDocuments, type StoredDocument } from "../../../lib/documents";
import { listAlerts } from "../../../lib/alerts";
import { hasPackAccess } from "../../../lib/entitlements";
import { getRequiredDocuments } from "../packContent";
import { getPackBySlug, localizedPack } from "../packsData";
import { documentLabel, documentLabels } from "../../../i18n/documents";
import { getLang, getMessages } from "../../../i18n/server";
import PackWorkspace from "./PackWorkspace";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const [{ slug }, m] = await Promise.all([params, getMessages()]);
  const pack = getPackBySlug(slug);
  return { title: pack ? localizedPack(m, pack).title : "Pack" };
}

/**
 * Paywall for a pack.
 *
 * The check runs on the server against the entitlements written by the Stripe
 * webhook, so it cannot be bypassed from the browser the way the previous
 * localStorage flag could.
 */
export default async function PackPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const [{ slug }, m, lang] = await Promise.all([params, getMessages(), getLang()]);
  const found = getPackBySlug(slug);

  if (!found) {
    return (
      <div className="bg-gray-50 min-h-screen">
        <div className="max-w-5xl mx-auto px-4 md:px-8 py-12">
          <h1 className="text-2xl md:text-3xl font-bold text-gray-900">
            {m.workspace.notFoundTitle}
          </h1>
          <p className="text-gray-600 mt-2">{m.workspace.notFoundText}</p>
          <Link
            href="/nosPacks"
            className="inline-block mt-6 bg-brand-600 text-white px-4 py-2 rounded-lg"
          >
            {m.workspace.backToPacks}
          </Link>
        </div>
      </div>
    );
  }

  const pack = localizedPack(m, found);
  const session = await auth();
  if (!session?.user?.id) {
    redirect(`/login?callbackUrl=/packs/${pack.slug}`);
  }

  if (!(await hasPackAccess(session.user.id, pack.slug))) {
    redirect(`/payment/${pack.slug}`);
  }

  // Already-filed pieces. If the service is down the workspace still opens,
  // and says so instead of showing an empty, misleading checklist.
  let documents: StoredDocument[] | null = null;
  try {
    documents = await listDocuments(session.user.id, pack.slug);
  } catch (error) {
    console.error("[packs] could not load documents", error);
  }

  // Alerts on this pack's own pieces.
  const ids = new Set((documents ?? []).map((d) => d.id));
  const alerts = (await listAlerts(session.user.id))
    .filter((a) => ids.has(a.document_id))
    .map((a) => ({ ...a, document_type: documentLabel(lang, a.document_type) }));

  // Paid content leaves the server only here, once access is confirmed.
  const requiredDocuments = getRequiredDocuments(pack.slug);
  return (
    <PackWorkspace
      pack={{
        ...pack,
        requiredDocuments,
        documentLabels: documentLabels(lang, [
          ...requiredDocuments,
          ...(documents ?? []).map((d) => d.documentType),
        ]),
      }}
      initialDocuments={documents}
      alerts={alerts}
    />
  );
}

import { getEmDashEntry } from "emdash";
import type { FilterParam } from "./gallery-filter";

/** Taxonomies on the projects collection, in filter-bar order. */
export const PROJECT_TAXONOMIES = [
	{ name: "project_type", param: "type", label: "Type" },
	{ name: "project_subject", param: "subject", label: "Subject" },
	{ name: "project_stage", param: "stage", label: "Stage" },
	{ name: "project_media", param: "media", label: "Media" },
] as const satisfies readonly { name: string; param: FilterParam; label: string }[];

export type TaxonomyName = (typeof PROJECT_TAXONOMIES)[number]["name"];

interface Term {
	slug: string;
	label: string;
}

/** Every term on an entry across the four taxonomies, in filter-bar order. */
export function projectTermLabels(
	terms: Partial<Record<string, Term[] | undefined>> | undefined,
): string[] {
	if (!terms) return [];
	return PROJECT_TAXONOMIES.flatMap(({ name }) =>
		(terms[name] ?? []).map((t) => t.label),
	);
}

/** The single "Site content" entry: logo, hero, about copy, footer. */
export async function getSiteContent() {
	const { entry, cacheHint } = await getEmDashEntry("site", "global");
	return { site: entry?.data, cacheHint };
}

interface MediaLike {
	src?: string;
	url?: string;
	provider?: string;
	meta?: Record<string, unknown>;
}

/**
 * Public URL of the full-size file behind an image or file field value.
 * Local media only carries a storage key, so resolve it through storage.
 */
export function mediaUrl(
	locals: App.Locals,
	value: MediaLike | null | undefined,
): string | undefined {
	if (!value) return undefined;
	const key =
		typeof value.meta?.storageKey === "string" ? value.meta.storageKey : undefined;
	if (key) return publicFileUrl(locals, key);
	const url = value.src || value.url;
	// Portable Text images store the internal proxy URL; map it to public storage.
	if (url?.startsWith(INTERNAL_MEDIA_PREFIX)) {
		return publicFileUrl(locals, decodeURIComponent(url.slice(INTERNAL_MEDIA_PREFIX.length)));
	}
	return url || undefined;
}

const INTERNAL_MEDIA_PREFIX = "/_emdash/api/media/file/";

function publicFileUrl(locals: App.Locals, key: string): string {
	return locals.emdash?.getPublicMediaUrl?.(key) ?? `${INTERNAL_MEDIA_PREFIX}${key}`;
}

/** A Portable Text image node (or gallery image) as stored by the editor. */
export interface PTImageNode {
	_key?: string;
	asset?: { _ref?: string; url?: string; provider?: string; meta?: Record<string, unknown> };
	alt?: string;
	caption?: string;
	width?: number;
	height?: number;
	focalX?: number;
	focalY?: number;
	blurhash?: string;
	dominantColor?: string;
	displayWidth?: number;
	displayHeight?: number;
	alignment?: string;
	link?: string | { href: string; blank?: boolean };
}

/** Turn a Portable Text image node into the media value `<Image>` expects. */
export function ptImageToMedia(node: PTImageNode) {
	const asset = node.asset ?? {};
	return {
		id: asset._ref ?? "",
		src: asset.url,
		provider: asset.provider ?? "local",
		meta: asset.meta,
		alt: node.alt ?? "",
		width: node.width,
		height: node.height,
		focalX: node.focalX,
		focalY: node.focalY,
		blurhash: node.blurhash,
		dominantColor: node.dominantColor,
	};
}

/**
 * Replace `#pdf` link targets with the project's PDF file URL. Lets editors
 * link the uploaded PDF from body text without pasting a media URL.
 */
export function resolvePdfLinks<T>(value: T, pdfUrl: string | undefined): T {
	if (!pdfUrl || !Array.isArray(value)) return value;
	return value.map((block) => {
		if (!block || typeof block !== "object" || !Array.isArray(block.markDefs)) return block;
		if (!block.markDefs.some((d: { href?: string }) => d?.href === "#pdf")) return block;
		return {
			...block,
			markDefs: block.markDefs.map((d: { href?: string }) =>
				d?.href === "#pdf" ? { ...d, href: pdfUrl } : d,
			),
		};
	}) as T;
}

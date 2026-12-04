/**
 * Gallery filter state and matching. Shared by the server render (initial,
 * URL-driven state) and the browser (live filtering), so keep it free of
 * server-only imports.
 */

/** Query-string parameters, in summary order. */
export const FILTER_PARAMS = ["type", "subject", "stage", "media"] as const;
export type FilterParam = (typeof FILTER_PARAMS)[number];

/** The Refine panel's taxonomies (everything except type). */
export const REFINE_PARAMS = ["subject", "stage", "media"] as const satisfies readonly FilterParam[];

/** One selected term slug per parameter; absent means All / Any. */
export type Selection = Partial<Record<FilterParam, string>>;

/** A project's term slugs per parameter. */
export type ProjectTerms = Record<FilterParam, string[]>;

/** Preferred order for the type line. Types not listed follow, in CMS order. */
export const TYPE_ORDER = ["concept-art", "illustration", "narrative", "3d", "study"];

export function matches(project: ProjectTerms, selection: Selection): boolean {
	return FILTER_PARAMS.every((param) => {
		const value = selection[param];
		return !value || project[param].includes(value);
	});
}

/** How many projects would match if `param` were set to `value`. */
export function countIf(
	projects: ProjectTerms[],
	selection: Selection,
	param: FilterParam,
	value: string,
): number {
	const next = { ...selection, [param]: value };
	return projects.filter((p) => matches(p, next)).length;
}

/** Read a selection from the query string, keeping only known slugs. */
export function readSelection(
	params: URLSearchParams,
	valid: Record<FilterParam, Set<string>>,
): Selection {
	const selection: Selection = {};
	for (const param of FILTER_PARAMS) {
		const value = params.get(param);
		if (value && valid[param].has(value)) selection[param] = value;
	}
	return selection;
}

/** `?type=…&subject=…` with All / Any omitted; empty string when unfiltered. */
export function toQuery(selection: Selection): string {
	const params = new URLSearchParams();
	for (const param of FILTER_PARAMS) {
		const value = selection[param];
		if (value) params.set(param, value);
	}
	const qs = params.toString();
	return qs ? `?${qs}` : "";
}

export function refineCount(selection: Selection): number {
	return REFINE_PARAMS.filter((param) => selection[param]).length;
}

export function countLabel(n: number): string {
	return `${n} ${n === 1 ? "project" : "projects"}`;
}

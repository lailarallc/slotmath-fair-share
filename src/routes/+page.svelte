<script>
	// Slot Math — single scrolling page, three view sections + shared CTA.
	//   #dollarizer (V1) · #index (V2) · #heatmap (V3)
	import { afterNavigate } from '$app/navigation';
	import { universe } from '../../reference/canonical_values.json';
	import { retailerLabel } from '$lib/displayLabels.js';
	let { data } = $props();
	const m = data.slotmath.metadata;
	const cells = data.slotmath.cells;

	const byGapDesc = (a, b) => Math.abs(b.gap_dollars) - Math.abs(a.gap_dollars);
	const over = cells.filter((c) => c.verdict === 'OVER').sort(byGapDesc); // all non-club (invariant)
	const under = cells.filter((c) => c.verdict === 'UNDER').sort(byGapDesc); // all Costco / club
	const inBand = cells.filter((c) => c.verdict === 'in-band');
	const hero = over[0];
	const overTotal = over.reduce((s, c) => s + Math.abs(c.gap_dollars), 0);
	const maxOver = Math.abs(over[0].gap_dollars);
	const maxUnder = Math.abs(under[0].gap_dollars);
	const allByIndex = [...cells].sort((a, b) => a.index - b.index); // ascending: under → over
	// Counts in prose come from the data, spelled out below ten (house style), so a data
	// refresh cannot ship a stale "six" (audit 2026-09-23, fixed 2026-12-16).
	const WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'];
	const numWord = (n) => WORDS[n] ?? String(n);
	const capWord = (n) => numWord(n).charAt(0).toUpperCase() + numWord(n).slice(1);

	let showClub = $state(false);

	// Column headers. The thead prints these, and on phones each stacked cell labels
	// itself with the same text via data-label (DS Tables > Mobile, 2026-12-09).
	const OVER_COLS = ['Retailer · region', 'Index', 'Scan revenue over-covered'];
	const UNDER_COLS = ['Retailer · region', 'Index', 'Scan revenue under-shelved'];
	const INDEX_COLS = ['Retailer · region', 'Slots / sales', 'Index', 'Gap ($)'];

	const usd0 = (n) => '$' + Math.round(Math.abs(n)).toLocaleString('en-US');
	const usdBig = (n) => {
		const a = Math.abs(n);
		return a >= 1e6 ? '$' + (a / 1e6).toFixed(2) + 'M' : '$' + Math.round(a / 1000) + 'K';
	};
	const pct1 = (x) => (x * 100).toFixed(1) + '%';
	// Boundary cells (within NEAR_EDGE of a band bound) show 3 decimals so two rows that
	// both round to 1.30 with opposite verdicts (Kroger SE 1.299 in-band, Sprouts SE 1.301
	// over) read as "right at the line", not a contradiction. Done-when requirement.
	const NEAR_EDGE = 0.015;
	const nearEdge = (x) => Math.abs(x - m.band_lower) < NEAR_EDGE || Math.abs(x - m.band_upper) < NEAR_EDGE;
	const idx = (x) => (nearEdge(x) ? x.toFixed(3) : x.toFixed(2));
	const gapSigned = (g) => (g >= 0 ? '+' : '−') + usd0(g);
	const vClass = (v) => (v === 'in-band' ? 'v-inband' : v === 'UNDER' ? 'v-under' : 'v-over');

	// Distribution strip scale
	const AXIS_MIN = 0.3;
	const AXIS_MAX = 1.9;
	const CW = 700;
	const PADL = 40;
	const PADR = 40;
	const xScale = (i) => PADL + ((i - AXIS_MIN) / (AXIS_MAX - AXIS_MIN)) * (CW - PADL - PADR);
	const stripColor = { UNDER: 'var(--ll-hk-35)', OVER: 'var(--ll-tokyo-40)', 'in-band': 'var(--ll-london-40)' };

	// ── V3 Heatmap: region × banner grid, gap-$ ramp, channel filter in the URL ──
	// Fixed, legible order: over-shelved grocery/mass doors first (the defensive
	// story), the two proportional grocery banners next, club (Costco, under) last.
	const REGIONS = ['West', 'Southwest', 'Midwest', 'Northeast', 'Southeast'];
	const REGION_ABBR = { West: 'W', Southwest: 'SW', Midwest: 'MW', Northeast: 'NE', Southeast: 'SE' };
	const BANNERS = ['Walmart', 'Sprouts', 'Regional Group', 'Kroger', 'Whole Foods', 'Costco'];
	const CHANNELS = [
		{ key: 'all', label: 'All channels' },
		{ key: 'grocery', label: 'Grocery' },
		{ key: 'mass', label: 'Mass' },
		{ key: 'club', label: 'Club' }
	];

	const channelOf = {};
	const cellMap = {};
	for (const c of cells) {
		channelOf[c.retailer] = c.retail_channel;
		cellMap[c.retailer + '|' + c.region] = c;
	}
	const cellAt = (b, r) => cellMap[b + '|' + r];

	// URL is the single source of truth — reload restores, back button works.
	// Prerender bakes the neutral 'all' state (a static page can't read the query);
	// the client syncs `channel` from the real URL after every navigation.
	let channel = $state('all');
	afterNavigate(() => {
		const c = new URLSearchParams(location.search).get('channel');
		channel = c === 'grocery' || c === 'mass' || c === 'club' ? c : 'all';
	});
	const visibleBanners = $derived(
		channel === 'all' ? BANNERS : BANNERS.filter((b) => channelOf[b] === channel)
	);
	const hrefFor = (c) => (c === 'all' ? '/#heatmap' : `/?channel=${c}#heatmap`);

	// gap-$ ramp: verdict = hue (over→tokyo, under→hk, in-band→grey), |gap| = tier.
	function heatClass(c) {
		const a = Math.abs(c.gap_dollars);
		if (c.verdict === 'OVER') return a >= 3e5 ? 'over-3' : a >= 1.2e5 ? 'over-2' : 'over-1';
		if (c.verdict === 'UNDER') return a >= 7e5 ? 'under-3' : a >= 4e5 ? 'under-2' : 'under-1';
		return 'inband';
	}
	// Compact, signed $ for a grid tile: −$736K over-shelved, +$1.2M under-shelved.
	const usdCell = (n) => {
		const s = n < 0 ? '−$' : '+$';
		const a = Math.abs(n);
		return a >= 1e6 ? s + (a / 1e6).toFixed(1) + 'M' : a >= 1e3 ? s + Math.round(a / 1e3) + 'K' : s + Math.round(a);
	};

</script>

<nav class="subnav">
	<div class="subnav-inner">
		<a href="#dollarizer">Dollarizer</a>
		<a href="#index">Index</a>
		<a href="#heatmap">Heatmap</a>
	</div>
</nav>

<div class="lailara-container">
	<!-- ═══ V1 · DOLLARIZER ═══════════════════════════════════════════════════ -->
	<section id="dollarizer">
		<div class="hero ll-column">
			<p class="eyebrow">Over-shelved · defensive intel</p>
			<p class="ll-headline-number hero-number">{usdBig(hero.gap_dollars)}</p>
			<h1 class="ll-section-title hero-find">
				of scan revenue sits behind more shelf than it earns, at the {retailerLabel(hero.retailer, false)},
				{hero.region} region.
			</h1>
			<p class="hero-lede">
				At {numWord(over.length)} retailer-region cells, your authorized shelf runs ahead of your scan sales.
				The {retailerLabel(hero.retailer, false)}'s {hero.region} region leads: {pct1(hero.slot_share)} of your slots on
				{pct1(hero.dollar_share)} of your dollars, an index of {idx(hero.index)}. The tool
				computes this number from your own authorized slots and scan dollars. See it first, and
				walk into the reset with the answer already in hand.
			</p>
			<p class="invented">Cinderhaven Provisions is an invented company, and its figures are a synthetic dataset.</p>
		</div>

		<div class="block">
			<h2 class="ll-section-title">Where the shelf runs ahead of the sales</h2>
			<p class="subhead">
				{capWord(over.length)} conventional-grocery and mass cells, ranked by the scan revenue over-covered.
			</p>
			<div class="table-scroll">
				<table class="dollar-table" role="table" aria-label="Over-shelved cells by scan revenue over-covered">
					<thead role="rowgroup">
						<tr role="row">
							<th scope="col" role="columnheader">{OVER_COLS[0]}</th>
							<th scope="col" role="columnheader" class="num">{OVER_COLS[1]}</th>
							<th scope="col" role="columnheader" class="num wide">{OVER_COLS[2]}</th>
						</tr>
					</thead>
					<tbody role="rowgroup">
						{#each over as c (c.retailer + c.region)}
							<tr role="row">
								<td role="cell">
									<span class="rr">{retailerLabel(c.retailer)}</span>
									<span class="region">· {c.region}</span>
									<span class="chip chip-{c.retail_channel}">{c.retail_channel}</span>
								</td>
								<td role="cell" class="num" data-label={OVER_COLS[1]}>{idx(c.index)}</td>
								<td role="cell" class="num bar-cell" data-label={OVER_COLS[2]}>
									<span class="bar-num">{usd0(c.gap_dollars)}</span>
									<span class="bar-track">
										<span class="bar-fill over" style="width:{(Math.abs(c.gap_dollars) / maxOver) * 100}%"></span>
									</span>
								</td>
							</tr>
						{/each}
					</tbody>
					<tfoot role="rowgroup">
						<tr role="row">
							<td role="cell">Total over-covered</td>
							<td role="cell" class="num"></td>
							<td role="cell" class="num" data-label={OVER_COLS[2]}>{usd0(overTotal)}</td>
						</tr>
					</tfoot>
				</table>
			</div>
			<p class="footnote">
				Basis: retail scan revenue (CY2025). Over-covered = the scan-revenue scale by which a
				cell's share of authorized slots exceeds its share of scan dollars (above the
				{m.band_upper} band). Cinderhaven synthetic data ({universe.skus_total.all_time} SKUs, 6 retailers, {universe.stores_total.all_time} doors).
				The index is counted from authorized slots and scan dollars. The dollar gap is estimated
				from comparable-store scan revenue.
			</p>

			<aside class="crosslink">
				<span class="crosslink-label">Next</span>
				<p>
					Each over-shelved cell is a fix-or-kill question at the SKU level. The prepared answer
					lives in <a href="https://lailarallc.com/work/sku-portfolio-audit" target="_blank" rel="noopener">SKU
					Rationalization</a>: which items in that door earn the space, and which to cut.
				</p>
			</aside>
		</div>

		<div class="block">
			<button class="disclosure" onclick={() => (showClub = !showClub)} aria-expanded={showClub}>
				{showClub ? '−' : '+'} Club retailer: {under.length} under-shelved cells
			</button>
			{#if showClub}
				<div class="club-panel">
					<p class="caveat">
						The club retailer sells few SKUs at high velocity. A low index here is
						<strong>club-normal</strong>, not a literal {(1 / under[0].index).toFixed(1)}×
						slot-expansion case. Shown for completeness, kept out of the headline on purpose.
					</p>
					<div class="table-scroll">
						<table class="dollar-table" role="table" aria-label="Club retailer under-shelved cells">
							<thead role="rowgroup">
								<tr role="row">
									<th scope="col" role="columnheader">{UNDER_COLS[0]}</th>
									<th scope="col" role="columnheader" class="num">{UNDER_COLS[1]}</th>
									<th scope="col" role="columnheader" class="num wide">{UNDER_COLS[2]}</th>
								</tr>
							</thead>
							<tbody role="rowgroup">
								{#each under as c (c.retailer + c.region)}
									<tr role="row">
										<td role="cell">
											<span class="rr">{retailerLabel(c.retailer)}</span>
											<span class="region">· {c.region}</span>
											<span class="chip chip-club">club</span>
										</td>
										<td role="cell" class="num" data-label={UNDER_COLS[1]}>{idx(c.index)}</td>
										<td role="cell" class="num bar-cell" data-label={UNDER_COLS[2]}>
											<span class="bar-num">{usd0(c.gap_dollars)}</span>
											<span class="bar-track">
												<span class="bar-fill under" style="width:{(Math.abs(c.gap_dollars) / maxUnder) * 100}%"></span>
											</span>
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			{/if}
		</div>
	</section>

	<!-- ═══ V2 · INDEX ════════════════════════════════════════════════════════ -->
	<section id="index" class="block">
		<p class="eyebrow">The index · shelf vs. sales</p>
		<h2 class="ll-section-title index-verdict">
			Your shelf tracks your sales in {inBand.length} of {cells.length} cells. The other
			{under.length + over.length} miss, and they miss with a pattern.
		</h2>

		<div class="kpis">
			<div class="kpi kpi-under">
				<span class="kpi-n">{under.length}</span>
				<span class="kpi-l">under-shelved<br />all at the club retailer</span>
			</div>
			<div class="kpi kpi-inband">
				<span class="kpi-n">{inBand.length}</span>
				<span class="kpi-l">in band<br />{m.band_lower}-{m.band_upper}, proportional</span>
			</div>
			<div class="kpi kpi-over">
				<span class="kpi-n">{over.length}</span>
				<span class="kpi-l">over-shelved<br />grocery &amp; mass</span>
			</div>
		</div>

		<p class="index-lede">
			The club retailer is under-shelved in every region: club-normal, not an expansion order. The
			over-covered cells (national mass retailer, regional natural grocer, Regional Group) are where the tool
			computes an index above the band's {m.band_upper} ceiling. Below: all {cells.length} retailer-region cells, ranked by index.
		</p>

		<!-- Distribution strip -->
		<figure class="strip">
			<figcaption class="chart-title">Where every cell falls</figcaption>
			<div class="strip-wrap">
				<svg viewBox="0 0 {CW} 108" class="strip-svg" role="img"
					aria-label="Index distribution: {under.length} club cells below the {m.band_lower} band, {inBand.length} in band, {over.length} above {m.band_upper}">
					<!-- band -->
					<rect x={xScale(m.band_lower)} y="26" width={xScale(m.band_upper) - xScale(m.band_lower)}
						height="46" fill="var(--ll-london-95)" stroke="var(--ll-london-85)" stroke-width="1" />
					<!-- 1.0 reference -->
					<line x1={xScale(1)} x2={xScale(1)} y1="22" y2="76" stroke="var(--ll-london-40)"
						stroke-width="1" stroke-dasharray="2 3" />
					<!-- cell ticks -->
					{#each cells as c (c.retailer + c.region)}
						<line x1={xScale(c.index)} x2={xScale(c.index)} y1="30" y2="68"
							stroke={stripColor[c.verdict]} stroke-width="2.5" opacity="0.85" />
					{/each}
					<!-- axis labels -->
					<text x={xScale(m.band_lower)} y="90" text-anchor="middle" class="strip-lab">{m.band_lower}</text>
					<text x={xScale(1)} y="90" text-anchor="middle" class="strip-lab">1.0</text>
					<text x={xScale(m.band_upper)} y="90" text-anchor="middle" class="strip-lab">{m.band_upper}</text>
					<text x={xScale(AXIS_MIN)} y="90" text-anchor="start" class="strip-lab strip-lab-mute">0.3</text>
					<text x={xScale(AXIS_MAX)} y="90" text-anchor="end" class="strip-lab strip-lab-mute">1.9</text>
				</svg>
			</div>
			<div class="legend">
				<span class="lg lg-under">under-shelved</span>
				<span class="lg lg-inband">in band</span>
				<span class="lg lg-over">over-shelved</span>
			</div>
			<p class="footnote">
				Index = share of authorized slots ÷ share of scan dollars. "Slots" counts authorized
				items per door, an honest proxy for facings, which small brands don't track. The
				{m.band_lower}-{m.band_upper} band is shelf proportional to sales. n = {cells.length} retailer-region cells,
				CY2025.
			</p>
		</figure>

		<!-- 30-cell table -->
		<div class="table-scroll">
			<table class="dollar-table index-table" role="table" aria-label="All {cells.length} cells ranked by index">
				<thead role="rowgroup">
					<tr role="row">
						<th scope="col" role="columnheader">{INDEX_COLS[0]}</th>
						<th scope="col" role="columnheader" class="num col-footprint">{INDEX_COLS[1]}</th>
						<th scope="col" role="columnheader" class="num">{INDEX_COLS[2]}</th>
						<th scope="col" role="columnheader" class="num">{INDEX_COLS[3]}</th>
					</tr>
				</thead>
				<tbody role="rowgroup">
					{#each allByIndex as c (c.retailer + c.region)}
						<tr role="row" class={vClass(c.verdict)}>
							<td role="cell">
								<span class="rr">{retailerLabel(c.retailer)}</span>
								<span class="region">· {c.region}</span>
								<span class="chip chip-{c.retail_channel}">{c.retail_channel}</span>
							</td>
							<td role="cell" class="num col-footprint footprint" data-label={INDEX_COLS[1]}>{pct1(c.slot_share)} / {pct1(c.dollar_share)}</td>
							<td role="cell" class="num idx-cell {vClass(c.verdict)}" data-label={INDEX_COLS[2]}>
								{idx(c.index)}
								{#if nearEdge(c.index)}<span class="at-line">at the line</span>{/if}
							</td>
							<td role="cell" class="num gap-cell {vClass(c.verdict)}" data-label={INDEX_COLS[3]}>{gapSigned(c.gap_dollars)}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
		<p class="footnote">
			Gap ($) = scan-revenue scale of the mis-allocation; positive = under-shelved (expansion),
			negative = over-shelved. Sorted by index, low to high. Retail scan revenue, CY2025.
		</p>
	</section>

	<!-- ═══ V3 · HEATMAP ══════════════════════════════════════════════════════ -->
	<section id="heatmap" class="block">
		<p class="eyebrow">Which door first</p>
		<h2 class="ll-section-title heatmap-title">
			The {retailerLabel(hero.retailer, false)}'s {hero.region} region is the first door to defend: {usdBig(hero.gap_dollars)}
			of shelf ahead of its sales.
		</h2>
		<p class="index-lede">
			Every retailer-region cell, colored by the scan-revenue gap. Berry runs over-shelved: the
			tool's defensive-intel number, and the one to walk in with. Teal runs under-shelved
			(all club). Grey is proportional. Filter to a channel to isolate the clean grocery story.
		</p>

		<div class="channel-toggle" role="group" aria-label="Filter by retail channel">
			{#each CHANNELS as ch (ch.key)}
				<a
					class="seg"
					class:seg-active={channel === ch.key}
					aria-current={channel === ch.key ? 'true' : undefined}
					href={hrefFor(ch.key)}>{ch.label}</a>
			{/each}
		</div>

		<div class="table-scroll">
			<table class="heat-table" role="table" aria-label="Scan-revenue gap by banner and region">
				<thead role="rowgroup">
					<tr role="row">
						<th scope="col" role="columnheader" class="corner">Banner</th>
						{#each REGIONS as r (r)}
							<th scope="col" role="columnheader" class="reg-h" title={r}>{REGION_ABBR[r]}</th>
						{/each}
					</tr>
				</thead>
				<tbody role="rowgroup">
					{#each visibleBanners as b (b)}
						<tr role="row">
							<th scope="row" role="rowheader" class="ban-h">
								<span class="rr">{retailerLabel(b)}</span>
								<span class="chip chip-{channelOf[b]}">{channelOf[b]}</span>
							</th>
							{#each REGIONS as r (r)}
								{@const c = cellAt(b, r)}
								{#if c}
									<td role="cell" class="heat {heatClass(c)}" data-label={r}
										title="{retailerLabel(b)} · {r}: index {idx(c.index)}, {gapSigned(c.gap_dollars)} ({c.verdict})">
										{usdCell(c.gap_dollars)}
									</td>
								{:else}
									<td role="cell" class="heat inband" data-label={r}>n/a</td>
								{/if}
							{/each}
						</tr>
					{/each}
				</tbody>
			</table>
		</div>

		<div class="heat-legend" aria-hidden="true">
			<span class="hg"><i class="sw over-3"></i><i class="sw over-2"></i><i class="sw over-1"></i> Over-shelved</span>
			<span class="hg"><i class="sw inband"></i> In band</span>
			<span class="hg"><i class="sw under-1"></i><i class="sw under-2"></i><i class="sw under-3"></i> Under-shelved (club)</span>
		</div>

		<p class="footnote">
			Color = signed scan-revenue gap (CY2025); darker = larger. −$ over-shelved (over the {m.band_upper}
			band), +$ under-shelved (under {m.band_lower}). n = {cells.length} retailer-region cells.
		</p>
		{#if channel === 'all' || channel === 'club'}
			<p class="footnote heat-club-note">
				The club retailer reads under-shelved in every region: club-normal, not an expansion order.
				In the map for channel awareness, out of the defensive headline.
			</p>
		{/if}

		<aside class="crosslink heat-pairing">
			<span class="crosslink-label">Pair with</span>
			<p>
				The map names the door. Which items inside it earn their slots is the companion
				question. Spin Rate's hidden-gem quadrant answers it, one banner at a time.
			</p>
		</aside>
	</section>

	<!-- ═══ ROADMAP · CLIENT MODE (described — F1, no compute) ═════════════════ -->
	<section id="roadmap" class="block">
		<p class="eyebrow">Roadmap · client mode</p>
		<h2 class="ll-section-title roadmap-title">
			What category data would add: true category Fair Share.
		</h2>
		<p class="index-lede">
			This demo measured your shelf against your own sales: a within-footprint index, on the
			doors you already stock. It is honest, and it is blind to the rest of the category: it
			cannot see a competitor outselling you on the same shelf, or a banner where the category
			runs twice the size your own sales imply. Category data closes that gap.
		</p>
		<p class="index-lede">
			With a syndicated category extract, the tool's client mode computes <strong>true category Fair
			Share</strong>: your share of the category's authorized slots ÷ your share of the
			category's sales, per retailer and region. Not "is your shelf proportional to your sales,"
			but "is it proportional to the category's": one number for every
			door.
		</p>

		<h3 class="roadmap-sub">The extracts it accepts: IRI, Circana, or SPINS</h3>
		<div class="extract-cards">
			<div class="extract-card">
				<span class="ec-n">1</span>
				<p class="ec-h">Category sales</p>
				<p class="ec-b">
					Total-category dollar and unit sales by retailer × region, 52-week and latest period.
					The denominator each door is measured against.
				</p>
			</div>
			<div class="extract-card">
				<span class="ec-n">2</span>
				<p class="ec-h">Distribution</p>
				<p class="ec-b">
					%ACV and TDP for the category and for your items, by retailer. The category's slot
					count: the shelf the category commands, not just the shelf you hold.
				</p>
			</div>
			<div class="extract-card">
				<span class="ec-n">3</span>
				<p class="ec-h">Your brand in the category</p>
				<p class="ec-b">
					Your dollar share, unit share, and distribution inside the category definition you
					choose. The numerator.
				</p>
			</div>
		</div>
		<p class="footnote">
			Three extracts, one grain: retailer × region. Client mode maps them to the doors in this
			demo and recomputes every index against the full category. No category data is loaded here.
			This panel describes the inputs; it does not compute on them.
		</p>
	</section>
</div>

<style>
	.lailara-container { color: var(--ll-london-20); }
	section[id] { scroll-margin-top: 126px; } /* clears the 80px frame header + 45px sub-nav */

	/* Sub-nav */
	.subnav {
		position: sticky;
		top: var(--ll-nav-height);
		z-index: 40;
		background: var(--ll-canvas);
		border-bottom: 1px solid var(--ll-london-85);
	}
	.subnav-inner {
		max-width: var(--ll-max-width);
		margin: 0 auto;
		padding: 0 24px;
		display: flex;
		gap: 24px;
		height: 44px;
		align-items: center;
	}
	.subnav a {
		font-family: var(--ll-sans);
		font-size: 14px;
		font-weight: 600;
		color: var(--ll-london-35);
		text-decoration: none;
	}
	.subnav a:hover { color: var(--ll-chicago-20); }

	/* Hero */
	.hero { padding-top: 8px; }
	.eyebrow {
		font-family: var(--ll-sans);
		text-transform: uppercase;
		letter-spacing: 0.08em;
		font-size: 13px;
		font-weight: 600;
		color: var(--ll-hk-25);
		margin: 0 0 12px;
	}
	.hero-number { color: var(--ll-london-5); margin: 0; }
	.hero-find { color: var(--ll-london-5); margin: 8px 0 16px; font-weight: 700; }
	.hero-lede {
		font-family: var(--ll-sans);
		font-size: 17px;
		line-height: 1.6;
		color: var(--ll-london-20);
		margin: 0;
	}

	.invented {
		font-size: 14px;
		color: var(--ll-london-35);
		margin: 12px 0 0;
	}

	/* Blocks / section rhythm */
	.block {
		margin-top: 48px;
		padding-top: 32px;
		border-top: 1px solid var(--ll-london-85);
	}
	.subhead {
		font-family: var(--ll-sans);
		font-size: 15px;
		color: var(--ll-london-35);
		margin: 6px 0 20px;
		max-width: var(--ll-body-max-width);
	}

	/* Table as chart (shared) */
	.table-scroll { overflow-x: auto; }
	.dollar-table {
		width: 100%;
		min-width: 460px;
		border-collapse: collapse;
		font-family: var(--ll-sans);
		font-size: 15px;
	}
	.dollar-table th, .dollar-table td {
		padding: 12px 12px;
		border-bottom: 1px solid var(--ll-london-85);
		text-align: left;
		vertical-align: middle;
	}
	.dollar-table thead th {
		font-size: 12px;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		color: var(--ll-london-35);
		border-bottom: 1px solid var(--ll-london-40);
	}
	.dollar-table .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
	.dollar-table .wide { min-width: 220px; }
	.dollar-table tfoot td {
		font-weight: 700;
		color: var(--ll-london-5);
		border-bottom: none;
		border-top: 1px solid var(--ll-london-40);
	}
	.rr { font-weight: 600; color: var(--ll-london-5); white-space: nowrap; }
	.region { color: var(--ll-london-35); }
	.chip {
		display: inline-block;
		font-size: 11px;
		font-weight: 500;
		letter-spacing: 0.02em;
		padding: 1px 6px;
		margin-left: 6px;
		border-radius: var(--ll-radius);
		background: var(--ll-london-95);
		color: var(--ll-london-35);
		vertical-align: middle;
	}
	.chip-club { background: var(--ll-sg-95); color: var(--ll-sg-35); }

	.bar-cell { min-width: 200px; }
	.bar-num { display: block; margin-bottom: 5px; color: var(--ll-london-5); }
	.bar-track { display: block; width: 100%; height: 6px; background: var(--ll-london-90); border-radius: var(--ll-radius); }
	.bar-fill { display: block; height: 6px; border-radius: var(--ll-radius); }
	.bar-fill.over { background: var(--ll-tokyo-40); }
	.bar-fill.under { background: var(--ll-hk-35); }

	.footnote {
		font-family: var(--ll-sans);
		font-size: 11px;
		font-style: italic;
		color: var(--ll-london-35);
		margin: 14px 0 0;
		max-width: var(--ll-body-max-width);
	}

	/* Cross-link */
	.crosslink {
		display: flex;
		gap: 14px;
		align-items: baseline;
		margin-top: 24px;
		padding: 16px 18px;
		background: var(--ll-london-95);
		border-left: 3px solid var(--ll-chicago-20);
	}
	.crosslink-label {
		font-family: var(--ll-sans);
		text-transform: uppercase;
		letter-spacing: 0.06em;
		font-size: 12px;
		font-weight: 600;
		color: var(--ll-chicago-20);
		flex-shrink: 0;
	}
	.crosslink p { margin: 0; max-width: var(--ll-body-max-width); font-family: var(--ll-sans); font-size: 15px; line-height: 1.55; color: var(--ll-london-20); }
	.crosslink a { color: var(--ll-london-20); text-decoration: underline; }
	.crosslink a:hover { color: var(--ll-chicago-20); }

	/* Disclosure */
	.disclosure {
		font-family: var(--ll-sans);
		font-size: 15px;
		font-weight: 600;
		color: var(--ll-london-20);
		background: none;
		border: none;
		padding: 0;
		cursor: pointer;
	}
	.disclosure:hover { color: var(--ll-chicago-20); }
	.club-panel { margin-top: 16px; }
	.caveat {
		font-family: var(--ll-sans);
		font-size: 15px;
		line-height: 1.55;
		color: var(--ll-london-20);
		background: var(--ll-sg-95);
		border-left: 3px solid var(--ll-sg-55);
		padding: 12px 16px;
		margin: 0 0 16px;
		max-width: var(--ll-body-max-width);
	}

	/* ── V2 Index view ── */
	.index-verdict { color: var(--ll-london-5); margin: 8px 0 20px; max-width: var(--ll-body-max-width-wide); }
	.kpis { display: flex; gap: 16px; flex-wrap: wrap; margin: 0 0 20px; }
	.kpi {
		flex: 1 1 160px;
		padding: 14px 16px;
		background: var(--ll-london-95);
		border-top: 3px solid var(--ll-london-40);
	}
	.kpi-under { border-top-color: var(--ll-hk-35); }
	.kpi-over { border-top-color: var(--ll-tokyo-40); }
	.kpi-inband { border-top-color: var(--ll-london-40); }
	.kpi-n {
		display: block;
		font-family: var(--ll-serif);
		font-size: 34px;
		font-weight: 700;
		line-height: 1;
		color: var(--ll-london-5);
	}
	.kpi-l { display: block; font-family: var(--ll-sans); font-size: 13px; color: var(--ll-london-35); margin-top: 6px; line-height: 1.4; }
	.index-lede {
		font-family: var(--ll-sans);
		font-size: 17px;
		line-height: 1.6;
		color: var(--ll-london-20);
		margin: 0 0 24px;
		max-width: var(--ll-body-max-width);
	}

	/* Distribution strip */
	.strip { margin: 0 0 8px; }
	.chart-title { font-family: var(--ll-serif); font-size: 22px; font-weight: 700; line-height: 1.3; color: var(--ll-london-5); margin: 0 0 8px; }
	.strip-wrap { width: 100%; }
	.strip-svg { width: 100%; height: auto; display: block; }
	:global(.strip-lab) { font-family: var(--ll-sans); font-size: 13px; fill: var(--ll-london-35); }
	:global(.strip-lab-mute) { fill: var(--ll-london-40); }
	.legend { display: flex; gap: 18px; margin: 6px 0 0; }
	.lg { font-family: var(--ll-sans); font-size: 12px; color: var(--ll-london-35); display: flex; align-items: center; }
	.lg::before { content: ''; width: 12px; height: 3px; margin-right: 6px; display: inline-block; }
	.lg-under::before { background: var(--ll-hk-35); }
	.lg-inband::before { background: var(--ll-london-40); }
	.lg-over::before { background: var(--ll-tokyo-40); }

	/* Index table — fits mobile (no bar column); scrolls not needed */
	.index-table { min-width: 0; }
	.index-table tbody tr { border-left: 3px solid transparent; }
	.index-table tbody tr.v-under { border-left-color: var(--ll-hk-35); }
	.index-table tbody tr.v-over { border-left-color: var(--ll-tokyo-40); }
	.index-table tbody tr.v-inband { border-left-color: var(--ll-london-85); }
	.index-table td:first-child { padding-left: 12px; }
	.footprint { color: var(--ll-london-35); font-size: 13px; }
	.idx-cell { font-weight: 600; }
	.idx-cell.v-under, .gap-cell.v-under { color: var(--ll-hk-20); }
	.idx-cell.v-over, .gap-cell.v-over { color: var(--ll-tokyo-30); }
	.idx-cell.v-inband { color: var(--ll-london-20); }
	.gap-cell.v-inband { color: var(--ll-london-35); }
	.at-line {
		display: block;
		font-size: 10px;
		font-weight: 400;
		font-style: italic;
		color: var(--ll-london-40);
		letter-spacing: 0.02em;
		margin-top: 2px;
	}

	/* ── V3 Heatmap view ── */
	.heatmap-title { color: var(--ll-london-5); margin: 8px 0 20px; max-width: var(--ll-body-max-width-wide); }

	/* Channel toggle — segmented control, each segment a shareable URL */
	.channel-toggle {
		display: inline-flex;
		flex-wrap: wrap;
		border: 1px solid var(--ll-london-85);
		border-radius: var(--ll-radius);
		overflow: hidden;
		margin: 0 0 22px;
	}
	.seg {
		font-family: var(--ll-sans);
		font-size: 14px;
		font-weight: 600;
		color: var(--ll-london-35);
		text-decoration: none;
		padding: 8px 16px;
		background: var(--ll-canvas);
		border-right: 1px solid var(--ll-london-85);
	}
	.seg:last-child { border-right: none; }
	.seg:hover { color: var(--ll-chicago-20); background: var(--ll-london-95); }
	.seg-active, .seg-active:hover { background: var(--ll-chicago-20); color: #fff; }

	/* Heatmap grid — banners × regions, tiles gapped by border-spacing */
	.heat-table {
		border-collapse: separate;
		border-spacing: 3px;
		width: 100%;
		min-width: 360px;
		font-family: var(--ll-sans);
	}
	.heat-table .corner {
		text-align: left;
		font-size: 12px;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		color: var(--ll-london-35);
		padding: 0 8px 8px 0;
	}
	.heat-table .reg-h {
		text-align: center;
		font-size: 12px;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		color: var(--ll-london-35);
		padding: 0 0 8px;
	}
	.heat-table .ban-h {
		text-align: left;
		font-weight: 600;
		white-space: nowrap;
		padding: 0 12px 0 0;
	}
	td.heat {
		text-align: center;
		font-size: 13px;
		font-weight: 600;
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
		padding: 12px 6px;
		border-radius: var(--ll-radius);
	}
	td.over-3  { background: var(--ll-tokyo-40); color: #fff; }
	td.over-2  { background: var(--ll-tokyo-70); color: var(--ll-tokyo-5); }
	td.over-1  { background: var(--ll-tokyo-85); color: var(--ll-tokyo-5); }
	td.under-3 { background: var(--ll-hk-20);    color: #fff; }
	td.under-2 { background: var(--ll-hk-55);    color: var(--ll-hk-5); }
	td.under-1 { background: var(--ll-hk-85);    color: var(--ll-hk-5); }
	td.inband  { background: var(--ll-london-85); color: var(--ll-london-20); }

	/* Legend */
	.heat-legend { display: flex; flex-wrap: wrap; gap: 16px; margin: 14px 0 0; }
	.hg { display: inline-flex; align-items: center; gap: 4px; font-family: var(--ll-sans); font-size: 12px; color: var(--ll-london-35); }
	.sw { width: 14px; height: 14px; border-radius: var(--ll-radius); display: inline-block; }
	.sw.over-3  { background: var(--ll-tokyo-40); }
	.sw.over-2  { background: var(--ll-tokyo-70); }
	.sw.over-1  { background: var(--ll-tokyo-85); }
	.sw.under-3 { background: var(--ll-hk-20); }
	.sw.under-2 { background: var(--ll-hk-55); }
	.sw.under-1 { background: var(--ll-hk-85); }
	.sw.inband  { background: var(--ll-london-85); }
	.heat-club-note { color: var(--ll-london-40); }

	/* ── Roadmap / client-mode panel (F1, described) ── */
	.roadmap-title { color: var(--ll-london-5); margin: 8px 0 20px; max-width: var(--ll-body-max-width-wide); }
	.roadmap-sub {
		font-family: var(--ll-sans);
		font-size: 13px;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		color: var(--ll-london-35);
		margin: 28px 0 14px;
	}
	.extract-cards { display: flex; gap: 16px; flex-wrap: wrap; }
	.extract-card {
		flex: 1 1 220px;
		padding: 18px;
		background: var(--ll-london-95);
		border-top: 3px solid var(--ll-chicago-20);
	}
	.ec-n {
		display: inline-block;
		font-family: var(--ll-serif);
		font-size: 22px;
		font-weight: 700;
		line-height: 1;
		color: var(--ll-chicago-20);
	}
	.ec-h { font-family: var(--ll-sans); font-size: 16px; font-weight: 600; color: var(--ll-london-5); margin: 8px 0 6px; }
	.ec-b { font-family: var(--ll-sans); font-size: 14px; line-height: 1.5; color: var(--ll-london-20); margin: 0; }

	/* ── Closing state / CTA (F2) ── */
	.cta {
		display: inline-block;
		background: var(--ll-chicago-20);
		color: #fff;
		font-family: var(--ll-sans);
		font-weight: 600;
		font-size: 15px;
		padding: 12px 22px;
		border-radius: var(--ll-radius);
		text-decoration: none;
	}
	.cta:hover { background: var(--ll-chicago-10); }
	.cta:active { background: var(--ll-chicago-5); }

	/* Accessibility: visible focus on every interactive control (DS: 2px London-5, 2px offset) */
	.cta:focus-visible,
	.seg:focus-visible,
	.subnav a:focus-visible,
	.crosslink a:focus-visible,
	.disclosure:focus-visible {
		outline: 2px solid var(--ll-london-5);
		outline-offset: 2px;
	}

	@media (max-width: 640px) {
		.dollar-table { font-size: 13px; }
		.dollar-table th, .dollar-table td { padding: 10px 8px; }
		.crosslink { flex-direction: column; gap: 6px; }
		.col-footprint { display: none; } /* Index table: drop the extra column on mobile — 3 cols fit 375, no wall */
		.kpi-n { font-size: 28px; }

		/* Heatmap: shrink tiles, let long banner names wrap, drop chips to fit 375 */
		.heat-table { min-width: 0; border-spacing: 2px; }
		td.heat { font-size: 11px; padding: 9px 2px; }
		.heat-table .ban-h { white-space: normal; padding-right: 8px; font-size: 12px; }
		.heat-table .ban-h .rr { white-space: normal; } /* role labels run longer than the old names */
		.heat-table .ban-h .chip { display: none; }
		.heat-table .reg-h { font-size: 11px; }
		.seg { padding: 8px 12px; font-size: 13px; }
		.chart-title { font-size: 18px; }

		/* Tables stack as labeled blocks; nothing scrolls sideways
		   (DS Tables > Mobile, owner ruling 2026-12-09). */
		.table-scroll { overflow-x: visible; }
		.dollar-table, .heat-table { min-width: 0; }
		.dollar-table, .dollar-table tbody, .dollar-table tfoot, .dollar-table tr, .dollar-table td,
		.heat-table, .heat-table tbody, .heat-table tr, .heat-table th, .heat-table td {
			display: block;
			width: 100%;
			box-sizing: border-box;
		}
		.dollar-table thead, .heat-table thead {
			position: absolute;
			width: 1px;
			height: 1px;
			overflow: hidden;
			clip: rect(0 0 0 0);
			white-space: nowrap;
		}
		.dollar-table tbody tr, .heat-table tbody tr {
			padding: 8px 0;
			border-bottom: 1px solid var(--ll-london-90);
		}
		.dollar-table td { border: none; padding: 4px 12px; }
		.dollar-table .wide, .bar-cell { min-width: 0; }
		.dollar-table td[data-label], .heat-table td[data-label] {
			display: flex;
			justify-content: space-between;
			align-items: baseline;
			flex-wrap: wrap;
			gap: 0 12px;
			text-align: right;
			overflow-wrap: anywhere;
		}
		.dollar-table td[data-label]::before, .heat-table td[data-label]::before {
			content: attr(data-label);
			flex: 0 0 auto;
			text-align: left;
			font-family: var(--ll-sans);
			font-size: 13px;
			font-weight: 600;
			color: var(--ll-london-35);
		}
		.dollar-table td:empty { display: none; }
		.bar-cell .bar-track, .idx-cell .at-line { flex: 0 0 100%; }
		.dollar-table tfoot tr {
			background: var(--ll-london-95);
			border-top: 2px solid var(--ll-london-85);
			padding: 8px 0;
		}
		.dollar-table tfoot td { border-top: none; }
		/* Heatmap: one block per banner, one shaded tile per region. The label takes the
		   tile's own text color, so it keeps the contrast the ramp was built for. */
		.heat-table .ban-h { padding: 0 12px 4px; }
		.heat-table td.heat { font-size: 13px; padding: 8px 12px; margin-top: 2px; }
		.heat-table td.heat::before { color: inherit; }
	}
</style>

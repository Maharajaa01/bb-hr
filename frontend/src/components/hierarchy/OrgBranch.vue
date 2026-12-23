<script setup lang="ts">
import { levelColor, type OrgNode } from "@/lib/hierarchy"

import OrgCard from "./OrgCard.vue"
import OrgGroup from "./OrgGroup.vue"

/** A card and, below it, its branches joined by connector lines (see .bb-org in Hierarchy.vue). */
defineOptions({ name: "OrgBranch" })
withDefaults(defineProps<{ node: OrgNode; me?: string | null; isMatch: (n: OrgNode) => boolean; depth?: number }>(), { depth: 0 })
</script>

<template>
	<li class="org-li" :style="{ '--c': levelColor(depth) }">
		<OrgCard :node="node" :me="me" :match="isMatch(node)" :color="levelColor(depth)" />
		<ul v-if="node.branches.length" class="org-ul" :style="{ '--c': levelColor(depth + 1) }">
			<template v-for="b in node.branches" :key="b.key">
				<OrgBranch v-if="b.kind === 'person'" :node="b.node" :me="me" :is-match="isMatch" :depth="depth + 1" />
				<li v-else class="org-li"><OrgGroup :label="b.label" :members="b.members" :me="me" :is-match="isMatch" :color="levelColor(depth + 1)" /></li>
			</template>
		</ul>
	</li>
</template>

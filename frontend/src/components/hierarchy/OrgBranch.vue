<script setup lang="ts">
import type { OrgNode } from "@/lib/hierarchy"

import OrgCard from "./OrgCard.vue"
import OrgGroup from "./OrgGroup.vue"

/** A card and, below it, its branches joined by connector lines (see .bb-org in Hierarchy.vue). */
defineOptions({ name: "OrgBranch" })
defineProps<{ node: OrgNode; me?: string | null; isMatch: (n: OrgNode) => boolean }>()
</script>

<template>
	<li class="org-li">
		<OrgCard :node="node" :me="me" :match="isMatch(node)" />
		<ul v-if="node.branches.length" class="org-ul">
			<template v-for="b in node.branches" :key="b.key">
				<OrgBranch v-if="b.kind === 'person'" :node="b.node" :me="me" :is-match="isMatch" />
				<li v-else class="org-li"><OrgGroup :label="b.label" :members="b.members" :me="me" :is-match="isMatch" /></li>
			</template>
		</ul>
	</li>
</template>

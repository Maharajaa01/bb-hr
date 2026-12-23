<script setup lang="ts">
import IncompleteProfilesCard from "@/components/IncompleteProfilesCard.vue"
import AppBar from "@/components/ui/AppBar.vue"
</script>

<template>
	<div>
		<AppBar title="Employee Incomplete Report" back="/" />
		<IncompleteProfilesCard full />
	</div>
</template>

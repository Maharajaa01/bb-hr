<script setup lang="ts">
import BiometricPendingCard from "@/components/BiometricPendingCard.vue"
import AppBar from "@/components/ui/AppBar.vue"
</script>

<template>
	<div>
		<AppBar title="Biometric not registered" back="/" />
		<BiometricPendingCard full />
	</div>
</template>

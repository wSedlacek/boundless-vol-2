<script lang="ts">
  let { icon, tone, class: className }: { icon: string; tone?: string; class?: string } = $props();
</script>

<span aria-hidden="true" class={['ui-ic', tone, icon, className]}></span>

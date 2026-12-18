<script lang="ts">
  import { getNavigator } from '$lib/router';

  import { onMount } from 'svelte';

  onMount(() => {
    const navigate = getNavigator();
    void navigate('/', { replace: true, scrollToTop: false });
  });
</script>

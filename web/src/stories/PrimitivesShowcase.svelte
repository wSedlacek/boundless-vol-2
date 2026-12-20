<script lang="ts">
  import * as Card from '$lib/components/ui/card/index.js';
  import { Badge } from '$lib/components/ui/badge/index.js';
  import { Button } from '$lib/components/ui/button/index.js';
  import { ConfirmDeleteDialog, CopyButton, Link, Meter } from '$lib/components/ui-extras/index.js';

  let deleteOpen = $state(false);
</script>

<div data-no-translate class="mx-auto flex w-full max-w-5xl flex-col gap-5 text-foreground">
  <header class="flex flex-col gap-1 border-b border-border pb-3">
    <span class="text-2xs font-black tracking-widest uppercase text-primary">UI Primitives &amp; Extras</span>
    <h1 class="m-0 text-2xl font-black tracking-tight text-foreground">shadcn-svelte &amp; Boundless Extras</h1>
  </header>

  <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
    <Card.Root size="sm" class="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-none">
      <h2 class="m-0 text-xs font-extrabold tracking-wider uppercase text-muted-foreground">Buttons &amp; Badges</h2>
      <div class="flex flex-wrap items-center gap-2">
        <Button variant="default">Primary Action</Button>
        <Button variant="secondary">Secondary</Button>
        <Button variant="outline">Outline</Button>
        <Button variant="ghost">Ghost</Button>
        <Button variant="destructive">Reset Run</Button>
        <Button variant="link">Guide Link</Button>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <Button size="xs" variant="outline">Extra Small</Button>
        <Button size="sm" variant="outline">Small</Button>
        <Button size="default" variant="outline">Default</Button>
        <Button size="lg" variant="outline">Large</Button>
      </div>
      <div class="flex flex-wrap items-center gap-2 pt-1">
        <Badge variant="default">Level Cap 59</Badge>
        <Badge variant="secondary">Normal Mode</Badge>
        <Badge variant="outline">Hidden Grotto</Badge>
        <Badge variant="destructive">Nuzlocke Risk</Badge>
        <Badge variant="ghost">Optional</Badge>
      </div>
    </Card.Root>

    <Card.Root size="sm" class="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-none">
      <h2 class="m-0 text-xs font-extrabold tracking-wider uppercase text-muted-foreground">CopyButton &amp; Links</h2>
      <div class="flex flex-wrap items-center gap-2">
        <CopyButton text="Cherish Ball + Choice Scarf Excadrill" variant="outline" size="sm">
          <span>Copy Set</span>
        </CopyButton>
        <CopyButton text="make build-redux" variant="ghost" size="icon-sm" ariaLabel="Copy build command" />
      </div>
      <div class="flex flex-wrap items-center gap-4 pt-1 text-xs">
        <Link href="#route-19" tone="primary" underline="hover">Jump to Route 19</Link>
        <Link href="#cheren-gym" tone="default" underline="always">Aspertia Gym Spread</Link>
        <Link href="#pokedex" tone="muted" underline="hover">National Pokedex</Link>
      </div>
    </Card.Root>

    <Card.Root size="sm" class="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-none">
      <h2 class="m-0 text-xs font-extrabold tracking-wider uppercase text-muted-foreground">Meters</h2>
      <div class="flex flex-col gap-2.5">
        <Meter value={82} max={100} tone="primary" label="Unova Pokedex" valueText="246 / 300" />
        <Meter value={100} max={100} tone="success" label="Unova Badges" valueText="8 / 8" />
        <Meter value={64} max={100} tone="warning" label="Battle Subway Streak" valueText="32 / 50" />
        <Meter value={147} max={200} tone="info" label="Top Base Speed" valueText="147 Spe" />
      </div>
    </Card.Root>

    <Card.Root size="sm" class="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-none">
      <h2 class="m-0 text-xs font-extrabold tracking-wider uppercase text-muted-foreground">ConfirmDeleteDialog</h2>
      <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
        <span class="text-xs text-muted-foreground">Destructive tracker reset requires explicit confirmation:</span>
        <ConfirmDeleteDialog
          bind:open={deleteOpen}
          title="Clear Local Run Progress?"
          description="This clears all checked bosses, caught encounters, and badge timestamps stored in this browser."
          confirmText="Clear Run"
          cancelText="Keep Progress"
          onConfirm={() => {
            deleteOpen = false;
          }}
        >
          {#snippet trigger()}
            <Button variant="destructive" size="sm" onclick={() => (deleteOpen = true)}>Open Confirm Dialog</Button>
          {/snippet}
        </ConfirmDeleteDialog>
      </div>
    </Card.Root>
  </div>
</div>

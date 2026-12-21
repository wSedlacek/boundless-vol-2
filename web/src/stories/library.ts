import { mount } from 'svelte';
import '../styles/theme.css';
import ComponentLibrary from './ComponentLibrary.svelte';

const target = document.getElementById('library');
if (target) {
  mount(ComponentLibrary, { target });
}

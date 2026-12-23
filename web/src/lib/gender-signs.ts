// The game's font keeps the gender signs in the slots for the circled numbers 14 and 15.
export function genderSigns(text: string): string {
  return text.replaceAll('⑭', '♂').replaceAll('⑮', '♀');
}

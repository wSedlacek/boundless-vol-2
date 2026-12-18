// Workers send stable identifiers. Only the UI thread knows the active language.
export const patcherErrors = {
  codeTable: 'error.codeTable',
  patchSource: 'error.patchSource',
  overflow: 'error.overflow',
  addressEnd: 'error.addressEnd',
  streamEnd: 'error.streamEnd',
  integerEnd: 'error.integerEnd',
} as const;

export const passwordRules = [
  { label: '8-128 characters', test: (value: string) => value.length >= 8 && value.length <= 128 },
  { label: 'At least one uppercase letter', test: (value: string) => /\p{Lu}/u.test(value) },
  { label: 'At least one lowercase letter', test: (value: string) => /\p{Ll}/u.test(value) },
  { label: 'At least one number', test: (value: string) => /\d/.test(value) },
  { label: 'At least one special character', test: (value: string) => /[^\p{L}\p{N}\s]/u.test(value) },
  { label: 'No spaces', test: (value: string) => !/\s/.test(value) },
]

export const isPasswordValid = (value: string) => passwordRules.every((rule) => rule.test(value))

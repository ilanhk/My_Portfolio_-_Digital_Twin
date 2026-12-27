function env(name: string, fallback = '') {
  const value = import.meta.env[name]
  return typeof value === 'string' && value.length > 0 ? value : fallback
}

export const site = {
  name: 'Ilan Lieberman',
  email: env('VITE_CONTACT_EMAIL'),
  githubUrl: env('VITE_GITHUB_URL', 'https://github.com/ilanhk'),
  linkedinUrl: env(
    'VITE_LINKEDIN_URL',
    'https://www.linkedin.com/in/ilan-lieberman-9a1043132/',
  ),
  cvs: [
  { label: 'Software Engineer', url: import.meta.env.VITE_CV_SOFTWARE_ENGINEER_URL },
  { label: 'Full-Stack Developer', url: import.meta.env.VITE_CV_FULL_STACK_URL },
  { label: 'Backend Developer', url: import.meta.env.VITE_CV_BACKEND_URL },
  { label: 'AI Engineer', url: import.meta.env.VITE_CV_AI_URL },
  { label: 'Technical Support Engineer', url: import.meta.env.VITE_CV_SUPPORT_URL },
  { label: 'Solutions Engineer', url: import.meta.env.VITE_CV_SOLUTIONS_ENGINEER_URL },
].filter((cv) => cv.url),
  location: env('VITE_LOCATION', 'Ramat Gan, Israel'),
}

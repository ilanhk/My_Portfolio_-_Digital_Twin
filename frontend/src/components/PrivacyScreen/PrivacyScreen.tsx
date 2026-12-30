import { Link } from 'react-router-dom'
import { site } from '../../site'
import styles from './PrivacyScreen.module.css'

export default function PrivacyScreen() {
  return (
    <div className={styles.privacyScreen}>
      <h1>Privacy Policy</h1>
      <p>
        This site is run by {site.name}.
        {site.email ? <> Contact: <a href={`mailto:${site.email}`}>{site.email}</a>.</> : null}
      </p>

      <h2>What is stored</h2>
      <p>
        If you use the chat, I store the messages in that conversation, a
        conversation id, and a guest cookie so you can continue the same chat.
        IP addresses are used for rate limiting.
      </p>
      <p>
        If you create an account, I store your email, name, optional recruiter
        details you enter, and a password hash. Login sends a short-lived code
        to your email. If you share contact details in chat and agree to save
        them, I store that profile so I can follow up.
      </p>
      <p>
        Project pages can include images I upload. Those files live in object
        storage and are public.
      </p>

      <h2>Why</h2>
      <p>
        Chat data is used to answer your questions, keep conversation history,
        limit abuse, and improve the assistant (for example, questions it could
        not answer). Account data is used to sign you in and show your chats.
        Contact details are used only to reply to you about work.
      </p>

      <h2>Your choice</h2>
      <p>
        You do not have to provide personal information. You can browse
        projects without chatting. You can use the chat without leaving a name
        or email. Contact details are saved only after you agree.
      </p>

      <h2>Who receives it</h2>
      <p>
        Messages are sent to OpenAI to generate replies. Data is stored in
        PostgreSQL (Neon). Project images are stored on Cloudflare R2. Emails
        (verification, login codes, password reset, and messages I send you)
        go through Resend. The company that hosts this website also processes
        requests. Some of these providers process data outside Israel.
      </p>

      <h2>How long</h2>
      <p>
        Chat and visitor records are kept until you request deletion. There is
        no automatic deletion schedule. Backup copies and third-party providers
        may retain information separately.
      </p>

      <h2>Your rights</h2>
      <p>
        You can ask to see, correct, or delete your information
        {site.email ? <> by emailing <a href={`mailto:${site.email}`}>{site.email}</a></> : <> through <a href={site.linkedinUrl} target="_blank" rel="noopener noreferrer">LinkedIn</a></>}.
        I may need information to identify your records and verify your request.
        The chat displays a conversation reference after a reply; it helps locate
        the conversation but does not prove identity. Do not send passwords or
        cookie values.
      </p>

      <p><Link to="/">Back to the site</Link></p>
      <p className={styles.updated}>Last updated: 30 December 2026</p>
    </div>
  )
}

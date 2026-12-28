import { Outlet } from 'react-router-dom'
import Header from './components/Header/Header'
import Footer from './components/Footer/Footer'

import './App.css'

function App() {
  return (
    <>
     <a className="skipLink" href="#main-content">Skip to main content</a>
     <Header />
      <main id="main-content" className="mainContent" tabIndex={-1}>
        <Outlet />
      </main>
      <Footer /> 
    </>
  )
}

export default App

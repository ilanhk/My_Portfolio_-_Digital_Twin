import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import {
  createBrowserRouter,
  createRoutesFromElements,
  Route,
  RouterProvider
} from 'react-router-dom';
import { Provider } from 'react-redux'
import { store } from './app/store'
import './index.css'
import App from './App.tsx'

import AdminRoute from './components/Routes/AdminRoute'
import PrivateRoute from './components/Routes/PrivateRoute'

import HomeScreen from './pages/Home/HomeScreen'
import LoginScreen from './features/auth/Login/LoginScreen'
import RegisterScreen from './features/auth/Register/RegisterScreen'
import EmailVerifiedScreen from './features/auth/EmailVerified/EmailVerified' 
import ResetPasswordScreen from './features/auth/ResetPassword/ResetPasswordScreen'
import ForgotPasswordScreen from './features/auth/ForgotPassword/ForgotPasswordScreen'
import ProfileScreen from './features/users/ProfileScreen/ProfileScreen'
import UserManagementScreen from './features/users/UserManagementScreen/UserManagementScreen'
import VisitorManagementScreen from './features/visitors/VisitorManagementScreen/VisitorManagementScreen'
import UnknownQuestionsScreen from './features/unknownQuestions/UnknownQuestionsScreen/UnknownQuestionsScreen'
import ChatViewerScreen from './features/chat/ChatViewerScreen/ChatViewerScreen'


const router = createBrowserRouter(
  createRoutesFromElements(
    <Route path="/" element={<App />}>
      <Route index={true} path="/" element={<HomeScreen />} />
      <Route path="/login" element={<LoginScreen />} />
      <Route path="/register" element={<RegisterScreen />} />
      <Route path="/forgot-password" element={<ForgotPasswordScreen />} />
      <Route path="/reset-password" element={<ResetPasswordScreen />} />
      <Route path="/email-verified" element={<EmailVerifiedScreen />} />
      

      <Route path="" element={<PrivateRoute />}>
        <Route path="/profile" element={<ProfileScreen />} />
        
      </Route>

      <Route path="" element={<AdminRoute />}>
        <Route path="/user-management" element={<UserManagementScreen />} />
        <Route path="/visitor-management" element={<VisitorManagementScreen />} />
        <Route path="/chat-viewer" element={<ChatViewerScreen />} />
        <Route path="/unknown-questions" element={<UnknownQuestionsScreen />} />
      </Route>

    </Route>
  )
);

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Provider store={store}>
      <RouterProvider router={router} />
    </Provider>
  </StrictMode>,
)

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
import os
from config import MAILTRAP_HOST, MAILTRAP_PORT, MAILTRAP_USER, MAILTRAP_PASSWORD, FROM_EMAIL, APP_URL

class EmailService:
    """
    Servicio para enviar emails usando Mailtrap SMTP
    Compatible con MongoDB (sin cambios necesarios)
    """
    
    def __init__(self):
        # Configuración SMTP de Mailtrap desde config.py
        self.smtp_host = MAILTRAP_HOST
        self.smtp_port = MAILTRAP_PORT
        self.smtp_username = MAILTRAP_USER
        self.smtp_password = MAILTRAP_PASSWORD
        self.from_email = FROM_EMAIL
        self.from_name = "Tu Aplicación"
        
        # URL base de tu frontend
        self.frontend_url = os.getenv("FRONTEND_URL", APP_URL)
    
    def _send_email(self, to_email: str, subject: str, html_content: str, text_content: Optional[str] = None):
        """
        Método privado para enviar emails
        """
        try:
            # Crear mensaje
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = f"{self.from_name} <{self.from_email}>"
            message["To"] = to_email
            
            # Agregar contenido texto plano (fallback)
            if text_content:
                part1 = MIMEText(text_content, "plain")
                message.attach(part1)
            
            # Agregar contenido HTML
            part2 = MIMEText(html_content, "html")
            message.attach(part2)
            
            # Conectar y enviar
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.sendmail(self.from_email, to_email, message.as_string())
            
            print(f"✅ Email enviado exitosamente a {to_email}")
            return True
            
        except Exception as e:
            print(f"❌ Error enviando email: {str(e)}")
            return False
    
    def send_verification_email(self, to_email: str, username: str, token: str):
        """
        Envía email de verificación con token
        """
        verification_url = f"{self.frontend_url}/verify-email?token={token}"
        
        subject = "🔐 Verifica tu cuenta"
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                .container {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    border-radius: 10px;
                    padding: 30px;
                    color: white;
                }}
                .content {{
                    background: white;
                    border-radius: 8px;
                    padding: 30px;
                    margin-top: 20px;
                    color: #333;
                }}
                .button {{
                    display: inline-block;
                    padding: 15px 30px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                    font-weight: bold;
                    margin: 20px 0;
                }}
                .footer {{
                    text-align: center;
                    margin-top: 30px;
                    font-size: 12px;
                    color: #999;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>¡Bienvenido {username}! 🎉</h1>
                <p>Gracias por registrarte en nuestra plataforma.</p>
            </div>
            
            <div class="content">
                <h2>Verifica tu email</h2>
                <p>Para completar tu registro, por favor verifica tu dirección de email haciendo clic en el botón de abajo:</p>
                
                <center>
                    <a href="{verification_url}" class="button">
                        ✅ Verificar Email
                    </a>
                </center>
                
                <p>O copia y pega este enlace en tu navegador:</p>
                <p style="background: #f5f5f5; padding: 10px; border-radius: 5px; word-break: break-all;">
                    {verification_url}
                </p>
                
                <p><strong>⏰ Este enlace expirará en 24 horas.</strong></p>
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                
                <p style="font-size: 14px; color: #666;">
                    Si no creaste esta cuenta, puedes ignorar este email de forma segura.
                </p>
            </div>
            
            <div class="footer">
                <p>© 2025 Tu Aplicación. Todos los derechos reservados.</p>
            </div>
        </body>
        </html>
        """
        
        text_content = f"""
        ¡Bienvenido {username}!
        
        Gracias por registrarte. Para verificar tu email, visita:
        {verification_url}
        
        Este enlace expirará en 24 horas.
        
        Si no creaste esta cuenta, ignora este mensaje.
        """
        
        return self._send_email(to_email, subject, html_content, text_content)
    
    def send_welcome_email(self, to_email: str, username: str):
        """
        Envía email de bienvenida después de verificar
        """
        subject = "🎊 ¡Cuenta verificada exitosamente!"
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                .container {{
                    background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
                    border-radius: 10px;
                    padding: 30px;
                    color: white;
                    text-align: center;
                }}
                .content {{
                    background: white;
                    border-radius: 8px;
                    padding: 30px;
                    margin-top: 20px;
                    color: #333;
                }}
                .emoji {{
                    font-size: 48px;
                    margin: 20px 0;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="emoji">🎉</div>
                <h1>¡Cuenta Verificada!</h1>
                <p style="font-size: 18px;">Tu email ha sido confirmado exitosamente</p>
            </div>
            
            <div class="content">
                <h2>¡Hola {username}! 👋</h2>
                <p>Tu cuenta ha sido verificada correctamente. Ya puedes disfrutar de todas las funcionalidades de nuestra plataforma.</p>
                
                <h3>¿Qué puedes hacer ahora?</h3>
                <ul style="text-align: left;">
                    <li>✅ Acceder a tu perfil completo</li>
                    <li>✅ Configurar tus preferencias</li>
                    <li>✅ Explorar todas las funcionalidades</li>
                    <li>✅ Conectar con otros usuarios</li>
                </ul>
                
                <p>Si tienes alguna pregunta, no dudes en contactarnos.</p>
            </div>
            
            <div style="text-align: center; margin-top: 30px; font-size: 12px; color: #999;">
                <p>© 2025 Tu Aplicación. Todos los derechos reservados.</p>
            </div>
        </body>
        </html>
        """
        
        text_content = f"""
        ¡Cuenta Verificada!
        
        Hola {username},
        
        Tu email ha sido confirmado exitosamente. Ya puedes usar todas las funcionalidades de la plataforma.
        
        ¡Bienvenido!
        """
        
        return self._send_email(to_email, subject, html_content, text_content)
    
    def send_password_reset_email(self, to_email: str, username: str, token: str):
        """
        Envía email para resetear contraseña
        """
        reset_url = f"{self.frontend_url}/reset-password?token={token}"
        
        subject = "🔑 Recuperación de contraseña"
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                .container {{
                    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                    border-radius: 10px;
                    padding: 30px;
                    color: white;
                }}
                .content {{
                    background: white;
                    border-radius: 8px;
                    padding: 30px;
                    margin-top: 20px;
                    color: #333;
                }}
                .button {{
                    display: inline-block;
                    padding: 15px 30px;
                    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                    font-weight: bold;
                    margin: 20px 0;
                }}
                .warning {{
                    background: #fff3cd;
                    border-left: 4px solid #ffc107;
                    padding: 15px;
                    margin: 20px 0;
                    border-radius: 4px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🔑 Recuperación de Contraseña</h1>
                <p>Recibimos una solicitud para restablecer tu contraseña</p>
            </div>
            
            <div class="content">
                <h2>Hola {username},</h2>
                <p>Hemos recibido una solicitud para restablecer la contraseña de tu cuenta.</p>
                
                <center>
                    <a href="{reset_url}" class="button">
                        🔓 Restablecer Contraseña
                    </a>
                </center>
                
                <p>O copia y pega este enlace en tu navegador:</p>
                <p style="background: #f5f5f5; padding: 10px; border-radius: 5px; word-break: break-all;">
                    {reset_url}
                </p>
                
                <div class="warning">
                    <p><strong>⚠️ Importante:</strong></p>
                    <ul style="margin: 5px 0;">
                        <li>Este enlace expirará en 1 hora</li>
                        <li>Solo puedes usar este enlace una vez</li>
                    </ul>
                </div>
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                
                <p style="font-size: 14px; color: #666;">
                    <strong>¿No solicitaste este cambio?</strong><br>
                    Si no fuiste tú, ignora este email y tu contraseña permanecerá sin cambios.
                </p>
            </div>
            
            <div style="text-align: center; margin-top: 30px; font-size: 12px; color: #999;">
                <p>© 2025 Tu Aplicación. Todos los derechos reservados.</p>
            </div>
        </body>
        </html>
        """
        
        text_content = f"""
        Recuperación de Contraseña
        
        Hola {username},
        
        Recibimos una solicitud para restablecer tu contraseña. Para continuar, visita:
        {reset_url}
        
        Este enlace expirará en 1 hora.
        
        Si no solicitaste este cambio, ignora este mensaje.
        """
        
        return self._send_email(to_email, subject, html_content, text_content)
import requests

import template
from sqlalchemy import create_engine, Column, Integer, String, Boolean,and_
from sqlalchemy.orm import declarative_base, sessionmaker
DATABASE_URL = "postgresql+psycopg2://postgres:1234@127.0.0.1:5432/mydb?client_encoding=utf8"

# создаём подключение к БД
engine = create_engine(DATABASE_URL, echo=True)

# базовый класс моделей
Base = declarative_base()

# создаём фабрику сессий
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Contact(Base):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=True)
    phone = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=True)
    add_contact = Column(Boolean, default=False)
    send_contact = Column(Boolean, default=False)

# создаём таблицы
Base.metadata.create_all(bind=engine)



class WhatsAppRespond:
    def __init__(self, api_key: str,proxy: str):
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        self.base_url = "https://api.respond.io/v2"
        self.proxies = {"http": proxy, "https": proxy}
    def add_contact(self, first_name: str, last_name: str, phone: str, email: str):
        url = f"{self.base_url}/contacts"

        payload = {
            "firstName": first_name,
            "lastName": last_name,
            "phone": phone,
            "email": email,
            "language": "ms",
            "profilePic": "https://cdn.respond.io/profile_avatar.png",
            "countryCode": "MY",
            "custom_fields": [
                {
                    "name": "Company Website",
                    "value": "https://example.com"
                }
            ]
        }

        response = requests.post(url, json=payload, headers=self.headers,proxies=self.proxies).json()
        if response['code'] == '200':
            if email != '':
                return f'email:{email}'
            else:
                return f'phone:{phone}'
        return False, response

    def send_msg_text(self,identifier: str,text: str):
        url = f"{self.base_url}/contact/{identifier}/message"

        payload = {
            "channelId": 0,
            "message": {
                "type": "text",
                "text": text
            }
        }

        response = requests.post(url, json=payload, headers=self.headers,proxies=self.proxies)
        if response.status_code == 200:
            return True
        else:
            return False

    def send_msg_template(self, identifier: str,parameters: list = None):
        body_params = parameters if parameters is not None else template.parameters
        url = f"{self.base_url}/contact/{identifier}/message"

        payload =  {
            "channelId": 0,
            "message": {
            "type": "whatsapp_template",
            "template": {
                "name": "ordernumber",
                "languageCode": "en",
                "components": [
                    {
                        "type": "header",
                        "format": "image",
                        "parameters": [
                            {
                                "type": "image",
                                "image": { "link": "https://png.pngtree.com/templates/20181023/technology-logo-template-png_37582.jpg" }
                            }
                        ]
                    },
                    {
                        "type": "body",
                        "text": template.template,
                        "parameters": body_params
                    },
                    {
                        "type": "footer",
                        "text": "AcmeTech Innovations, Inc."
                    }
                    ]
                        }
                    }
                }

        response = requests.post(url, json=payload, headers=self.headers, proxies=self.proxies)
        if response.status_code == 200:
            return True
        else:
            return response.json()
db = SessionLocal()
app = WhatsAppRespond(api_key='', proxy='')
brons = open('contacts.txt', 'r',encoding='utf-8').read().splitlines()
text = open('text.txt',encoding='utf-8').read()
type_send = input('+/-: ') #+ отправка темплэйта - отправка текста
value_send_true = 0
value_send_false = 0
for bron_block in brons:
    bron = bron_block.split(';')
    email = bron[5]
    arival = bron[2]
    depart = bron[3]
    price = bron[4]
    phone = bron[6]
    company_name = bron[7]
    indef = bron[0]
    fio = bron[1]
    ferst_name = fio.split(' ')[0]
    last_name = fio.replace(f"{fio.split(' ')[0]} ",'')
    check = db.query(Contact).filter(and_(
                Contact.first_name == ferst_name,
                Contact.last_name == last_name,
                Contact.phone == phone,
                Contact.email == email,
                Contact.send_contact == True
            )).first()
    if check:
        continue
    check = db.query(Contact).filter(and_(
        Contact.first_name == ferst_name,
        Contact.last_name == last_name,
        Contact.phone == phone,
        Contact.email == email,
        Contact.add_contact == True
    )).first()
    if not check:
        contact = app.add_contact(first_name=ferst_name, last_name=last_name, phone=phone, email=email)
        if not contact[0]:
            print(f'Ошибка {email} {contact}')
            new_contact = Contact(
                first_name=ferst_name,
                last_name=last_name,
                phone=phone,
                email=email,
                add_contact=False,
                send_contact=False,
            )
            db.add(new_contact)
            db.commit()
            continue
        new_contact = Contact(
            first_name=ferst_name,
            last_name=last_name,
            phone=phone,
            email=email,
            add_contact=True,
            send_contact = False,
        )
        db.add(new_contact)
        db.commit()
    else:
        if email != '':
            contact = f'email:{email}'
        else:
            contact = f'phone:{phone}'
    if type_send == '+':
        send = app.send_msg_template(contact)
    elif type_send == '-':
        send = app.send_msg_text(contact,text)
    else:
        print('Выбран не существующий метод отправки')
        break
    if send:
        print(contact, 'успешно отправлен')
        db.query(Contact).filter(
            and_(
                Contact.first_name == ferst_name,
                Contact.last_name == last_name,
                Contact.phone == phone,
                Contact.email == email
            )
        ).update(
            {Contact.send_contact: True},
            synchronize_session=False
        )
        db.commit()
        value_send_true+=1
    else:
        print(contact,f'ошибка {send}')
        value_send_false+=1
    print(f'Отправлено {value_send_true+value_send_false} успешно {value_send_true} ошибки {value_send_false}')


import os
import requests
from bs4 import BeautifulSoup
import telegram
import asyncio
import random
import time
from datetime import datetime

# Configurações
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN')
CHANNEL_ID = os.environ.get('CHANNEL_ID')
ML_AFFILIATE_CODE = os.environ.get('ML_AFFILIATE_CODE')
AMAZON_AFFILIATE_TAG = os.environ.get('AMAZON_AFFILIATE_TAG')

# Headers para evitar bloqueios
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept-Language': 'pt-BR,pt;q=0.9',
}

async def buscar_ofertas_mercado_livre():
    """Busca ofertas com desconto no Mercado Livre"""
    ofertas = []
    
    # URLs de categorias com ofertas
    urls = [
        'https://www.mercadolivre.com.br/ofertas',
        'https://www.mercadolivre.com.br/ofertas#nav_header',
    ]
    
    for url in urls:
        try:
            response = requests.get(url, headers=HEADERS)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Buscar produtos com desconto
            produtos = soup.find_all('div', class_='promotion-item')[:5]
            
            for produto in produtos:
                try:
                    # Extrair informações
                    titulo = produto.find('p', class_='promotion-item__title').text.strip()
                    preco_atual = produto.find('span', class_='andes-money-amount__fraction').text.strip()
                    
                    # Buscar desconto
                    desconto_elem = produto.find('span', class_='promotion-item__discount')
                    if desconto_elem:
                        desconto = desconto_elem.text.strip()
                    else:
                        continue  # Pular se não tiver desconto
                    
                    # Pegar link original
                    link_elem = produto.find('a', class_='promotion-item__link')
                    if link_elem:
                        link_original = link_elem.get('href')
                        
                        # Adicionar código de afiliado
                        if '?' in link_original:
                            link_afiliado = f"{link_original}&{ML_AFFILIATE_CODE}"
                        else:
                            link_afiliado = f"{link_original}?{ML_AFFILIATE_CODE}"
                        
                        ofertas.append({
                            'titulo': titulo[:100],  # Limitar tamanho
                            'preco': preco_atual,
                            'desconto': desconto,
                            'link': link_afiliado,
                            'loja': 'Mercado Livre'
                        })
                except Exception as e:
                    continue
            
            time.sleep(random.uniform(1, 3))  # Delay entre requests
            
        except Exception as e:
            print(f"Erro ao buscar no ML: {e}")
    
    return ofertas[:10]  # Retornar máximo 10 ofertas

async def buscar_ofertas_amazon():
    """Busca ofertas na Amazon"""
    ofertas = []
    
    # URLs de ofertas do dia
    urls = [
        'https://www.amazon.com.br/deals',
        'https://www.amazon.com.br/gp/goldbox',
    ]
    
    for url in urls:
        try:
            response = requests.get(url, headers=HEADERS)
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Buscar deals
                deals = soup.find_all('div', class_='DealContent-module')[:5]
                
                for deal in deals:
                    try:
                        titulo_elem = deal.find('a', class_='a-link-normal')
                        if titulo_elem:
                            titulo = titulo_elem.text.strip()
                            
                            # Pegar ASIN do produto
                            link = titulo_elem.get('href')
                            if '/dp/' in link:
                                asin = link.split('/dp/')[1].split('/')[0]
                                # Criar link de afiliado
                                link_afiliado = f"https://www.amazon.com.br/dp/{asin}?tag={AMAZON_AFFILIATE_TAG}"
                                
                                # Buscar preço e desconto
                                preco_elem = deal.find('span', class_='a-price')
                                desconto_elem = deal.find('span', class_='a-text-price')
                                
                                if preco_elem:
                                    ofertas.append({
                                        'titulo': titulo[:100],
                                        'preco': preco_elem.text.strip(),
                                        'desconto': desconto_elem.text if desconto_elem else 'Oferta',
                                        'link': link_afiliado,
                                        'loja': 'Amazon'
                                    })
                    except:
                        continue
                
            time.sleep(random.uniform(1, 3))
            
        except Exception as e:
            print(f"Erro ao buscar na Amazon: {e}")
    
    return ofertas[:10]

async def enviar_para_telegram(ofertas):
    """Envia ofertas para o canal do Telegram"""
    bot = telegram.Bot(token=TELEGRAM_TOKEN)
    
    for oferta in ofertas:
        mensagem = f"""
🔥 *OFERTA IMPERDÍVEL!* 🔥

📦 *Produto:* {oferta['titulo']}
💰 *Preço:* R$ {oferta['preco']}
🏷️ *Desconto:* {oferta['desconto']}
🏪 *Loja:* {oferta['loja']}

🛒 *Compre agora:* {oferta['link']}

⚡ _Corra! Oferta por tempo limitado!_
"""
        
        try:
            await bot.send_message(
                chat_id=CHANNEL_ID,
                text=mensagem,
                parse_mode='Markdown',
                disable_web_page_preview=False
            )
            await asyncio.sleep(2)  # Delay entre mensagens
        except Exception as e:
            print(f"Erro ao enviar mensagem: {e}")

async def main():
    """Função principal"""
    print(f"Iniciando busca de ofertas - {datetime.now()}")
    
    # Buscar ofertas
    ofertas_ml = await buscar_ofertas_mercado_livre()
    ofertas_amazon = await buscar_ofertas_amazon()
    
    # Combinar e embaralhar ofertas
    todas_ofertas = ofertas_ml + ofertas_amazon
    random.shuffle(todas_ofertas)
    
    # Selecionar as melhores ofertas
    melhores_ofertas = todas_ofertas[:5]
    
    if melhores_ofertas:
        print(f"Encontradas {len(melhores_ofertas)} ofertas!")
        await enviar_para_telegram(melhores_ofertas)
    else:
        print("Nenhuma oferta encontrada")
    
    print("Processo finalizado!")

if __name__ == "__main__":
    asyncio.run(main())

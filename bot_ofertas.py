import os
import requests
from bs4 import BeautifulSoup
import telegram
import asyncio
import random
import time
from datetime import datetime
import json

# Configurações
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN')
USER_ID = os.environ.get('USER_ID')  # Seu ID pessoal no Telegram
AMAZON_AFFILIATE_TAG = os.environ.get('AMAZON_AFFILIATE_TAG')

# Headers para evitar bloqueios
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept-Language': 'pt-BR,pt;q=0.9',
}

async def buscar_ofertas_mercado_livre():
    """Busca ofertas com desconto no Mercado Livre e retorna informações para avaliação"""
    ofertas = []
    
    categorias_busca = [
        'eletronicos',
        'celulares',
        'informatica',
        'casa-moveis-decoracao',
        'ferramentas',
        'games'
    ]
    
    for categoria in categorias_busca:
        url = f'https://www.mercadolivre.com.br/ofertas#c_id=/home/promotions-recommendations/element&c_uid={categoria}'
        
        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Buscar produtos com desconto significativo
                produtos = soup.find_all('div', class_='promotion-item__container')[:3]
                
                for produto in produtos:
                    try:
                        titulo_elem = produto.find('p', class_='promotion-item__title')
                        preco_elem = produto.find('span', class_='andes-money-amount__fraction')
                        preco_original_elem = produto.find('s', class_='andes-money-amount')
                        desconto_elem = produto.find('span', class_='promotion-item__discount')
                        link_elem = produto.find('a', href=True)
                        
                        if titulo_elem and preco_elem and desconto_elem:
                            titulo = titulo_elem.text.strip()
                            preco_atual = preco_elem.text.strip()
                            desconto = desconto_elem.text.strip()
                            
                            # Extrair apenas números do desconto
                            desconto_num = int(''.join(filter(str.isdigit, desconto)))
                            
                            # Só incluir ofertas com desconto maior que 20%
                            if desconto_num >= 20:
                                link_produto = link_elem['href'] if link_elem else 'Link não disponível'
                                
                                # Limpar link de parâmetros de rastreamento
                                if '?' in link_produto:
                                    link_produto = link_produto.split('?')[0]
                                
                                ofertas.append({
                                    'titulo': titulo[:100],
                                    'preco_atual': f'R$ {preco_atual}',
                                    'preco_original': preco_original_elem.text.strip() if preco_original_elem else 'N/A',
                                    'desconto': desconto,
                                    'desconto_num': desconto_num,
                                    'link': link_produto,
                                    'loja': 'Mercado Livre',
                                    'categoria': categoria.replace('-', ' ').title()
                                })
                    except Exception as e:
                        continue
                
            time.sleep(random.uniform(2, 4))
            
        except Exception as e:
            print(f"Erro ao buscar categoria {categoria}: {e}")
    
    # Ordenar por maior desconto
    ofertas.sort(key=lambda x: x['desconto_num'], reverse=True)
    return ofertas[:10]

async def buscar_ofertas_amazon():
    """Busca ofertas na Amazon e prepara links com tag de afiliado"""
    ofertas = []
    
    urls_ofertas = [
        'https://www.amazon.com.br/deals?deals-widget=%257B%2522version%2522%253A1%252C%2522viewIndex%2522%253A0%252C%2522presetId%2522%253A%2522deals-collection-lightning-deals%2522%257D',
        'https://www.amazon.com.br/gp/goldbox?ref_=nav_cs_gb',
    ]
    
    for url in urls_ofertas:
        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Buscar cards de ofertas
                deals = soup.find_all(['div', 'span'], class_=lambda x: x and ('DealCard' in x or 'DealContent' in x))[:5]
                
                for deal in deals:
                    try:
                        # Procurar informações do produto
                        titulo_elem = deal.find(['a', 'span'], class_=lambda x: x and 'DealTitle' in x)
                        preco_elem = deal.find('span', class_=lambda x: x and 'DealPrice' in x)
                        desconto_elem = deal.find('span', class_=lambda x: x and ('BadgeText' in x or 'discount' in x))
                        
                        if titulo_elem:
                            titulo = titulo_elem.text.strip() if hasattr(titulo_elem, 'text') else 'Produto Amazon'
                            
                            # Tentar extrair ASIN do link
                            link_elem = deal.find('a', href=True)
                            if link_elem and '/dp/' in link_elem['href']:
                                asin = link_elem['href'].split('/dp/')[1].split('/')[0].split('?')[0]
                                link_afiliado = f"https://www.amazon.com.br/dp/{asin}?tag={AMAZON_AFFILIATE_TAG}"
                            else:
                                link_afiliado = f"https://www.amazon.com.br/deals?tag={AMAZON_AFFILIATE_TAG}"
                            
                            preco = preco_elem.text.strip() if preco_elem else "Ver na Amazon"
                            desconto = desconto_elem.text.strip() if desconto_elem else "Oferta Especial"
                            
                            ofertas.append({
                                'titulo': titulo[:100],
                                'preco_atual': preco,
                                'desconto': desconto,
                                'link': link_afiliado,
                                'loja': 'Amazon',
                                'categoria': 'Ofertas do Dia',
                                'tem_afiliado': True
                            })
                    except Exception as e:
                        continue
            
            time.sleep(random.uniform(2, 4))
            
        except Exception as e:
            print(f"Erro ao buscar ofertas Amazon: {e}")
    
    return ofertas[:8]

async def criar_relatorio_ofertas(ofertas_ml, ofertas_amazon):
    """Cria um relatório formatado das ofertas encontradas"""
    
    timestamp = datetime.now().strftime("%d/%m/%Y às %H:%M")
    
    relatorio = f"""
📊 **RELATÓRIO DE OFERTAS**
📅 {timestamp}

Encontrei {len(ofertas_ml) + len(ofertas_amazon)} ofertas interessantes para avaliação.

{'='*30}
"""
    
    if ofertas_ml:
        relatorio += "\n🛍️ **MERCADO LIVRE** (Requer geração manual de links)\n"
        relatorio += "⚠️ *Para publicar: Gere o link de afiliado no painel do ML*\n\n"
        
        for i, oferta in enumerate(ofertas_ml[:5], 1):
            relatorio += f"""
**{i}. {oferta['titulo']}**
💰 Preço: {oferta['preco_atual']} (era {oferta.get('preco_original', 'N/A')})
🏷️ Desconto: {oferta['desconto']}
📂 Categoria: {oferta['categoria']}
🔗 Link original: {oferta['link']}

➡️ *Ação necessária:* Acessar painel ML → Gerar link afiliado → Publicar no canal
{'-'*25}
"""
    
    if ofertas_amazon:
        relatorio += "\n\n📦 **AMAZON** (Links de afiliado já preparados)\n"
        relatorio += "✅ *Prontos para publicação direta*\n\n"
        
        for i, oferta in enumerate(ofertas_amazon[:5], 1):
            relatorio += f"""
**{i}. {oferta['titulo']}**
💰 Preço: {oferta['preco_atual']}
🏷️ {oferta['desconto']}
📂 {oferta['categoria']}
🔗 Link afiliado: {oferta['link']}

✨ *Pronto para copiar e publicar no canal*
{'-'*25}
"""
    
    relatorio += f"""

📝 **PRÓXIMOS PASSOS:**

1️⃣ Avalie quais ofertas valem a pena divulgar
2️⃣ Para produtos do ML: Gere os links no painel de afiliados
3️⃣ Para produtos Amazon: Links já estão prontos
4️⃣ Publique no canal com sua curadoria pessoal

💡 *Dica:* Priorize produtos com desconto acima de 30% e boa reputação
"""
    
    return relatorio

async def obter_id_usuario():
    """Função auxiliar para obter o ID do usuário - execute uma vez para descobrir seu ID"""
    bot = telegram.Bot(token=TELEGRAM_TOKEN)
    updates = await bot.get_updates()
    if updates:
        for update in updates:
            if update.message:
                print(f"User ID: {update.message.from_user.id}")
                print(f"Username: {update.message.from_user.username}")
                return update.message.from_user.id
    return None

async def enviar_relatorio_privado(relatorio):
    """Envia o relatório de ofertas diretamente para você via mensagem privada"""
    bot = telegram.Bot(token=TELEGRAM_TOKEN)
    
    try:
        # Dividir mensagem se for muito longa
        if len(relatorio) > 4000:
            partes = [relatorio[i:i+4000] for i in range(0, len(relatorio), 4000)]
            for parte in partes:
                await bot.send_message(
                    chat_id=USER_ID,
                    text=parte,
                    parse_mode='Markdown',
                    disable_web_page_preview=True
                )
                await asyncio.sleep(1)
        else:
            await bot.send_message(
                chat_id=USER_ID,
                text=relatorio,
                parse_mode='Markdown',
                disable_web_page_preview=True
            )
        
        print("Relatório enviado com sucesso!")
        return True
        
    except Exception as e:
        print(f"Erro ao enviar relatório: {e}")
        return False

async def main():
    """Função principal do bot de notificações"""
    print(f"Iniciando busca de ofertas - {datetime.now()}")
    
    # Buscar ofertas em ambas plataformas
    print("Buscando ofertas no Mercado Livre...")
    ofertas_ml = await buscar_ofertas_mercado_livre()
    
    print("Buscando ofertas na Amazon...")
    ofertas_amazon = await buscar_ofertas_amazon()
    
    # Criar relatório consolidado
    if ofertas_ml or ofertas_amazon:
        print(f"Total de ofertas encontradas: {len(ofertas_ml) + len(ofertas_amazon)}")
        relatorio = await criar_relatorio_ofertas(ofertas_ml, ofertas_amazon)
        
        # Enviar relatório privado
        await enviar_relatorio_privado(relatorio)
    else:
        print("Nenhuma oferta relevante encontrada nesta execução")
        await enviar_relatorio_privado("⚠️ Nenhuma oferta com desconto significativo foi encontrada nesta busca.")
    
    print("Processo finalizado!")

# Função especial para descobrir seu User ID
async def descobrir_user_id():
    """Execute esta função uma vez para descobrir seu ID no Telegram"""
    user_id = await obter_id_usuario()
    if user_id:
        print(f"\n✅ Seu User ID é: {user_id}")
        print("Adicione este ID nas configurações do GitHub como USER_ID")
    else:
        print("❌ Não foi possível obter o ID. Envie /start para seu bot primeiro")

if __name__ == "__main__":
    # Se quiser descobrir seu ID, descomente a linha abaixo e comente a de main()
    # asyncio.run(descobrir_user_id())
    asyncio.run(main())

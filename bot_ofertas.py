import os
import requests
from bs4 import BeautifulSoup
import telegram
import asyncio
import random
import time
from datetime import datetime
import re
import json

# Configurações
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN')
USER_ID = os.environ.get('USER_ID')
AMAZON_AFFILIATE_TAG = os.environ.get('AMAZON_AFFILIATE_TAG')

# Headers mais completos para evitar detecção
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate, br',
    'DNT': '1',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'Cache-Control': 'max-age=0'
}

def fazer_requisicao(url, tentativas=3):
    """Faz requisição com retry e tratamento de erro"""
    for i in range(tentativas):
        try:
            session = requests.Session()
            response = session.get(url, headers=HEADERS, timeout=15)
            if response.status_code == 200:
                return response
            print(f"Resposta {response.status_code} para {url}")
        except Exception as e:
            print(f"Erro na tentativa {i+1}: {e}")
            time.sleep(random.uniform(2, 5))
    return None

async def buscar_ofertas_mercado_livre_melhorado():
    """Busca ofertas no ML com estratégia melhorada"""
    print("Iniciando busca no Mercado Livre...")
    ofertas = []
    
    # URLs mais específicas de ofertas
    urls_ofertas = [
        'https://www.mercadolivre.com.br/ofertas',
        'https://www.mercadolivre.com.br/ofertas?container_id=MLB779362-1',
        'https://www.mercadolivre.com.br/ofertas?promotion_type=deal_of_the_day',
        'https://lista.mercadolivre.com.br/eletronicos-audio-video/_Deal_do-dia',
        'https://lista.mercadolivre.com.br/informatica/_Deal_hoje'
    ]
    
    for url in urls_ofertas:
        print(f"Buscando em: {url}")
        response = fazer_requisicao(url)
        
        if response:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Estratégia 1: Buscar por diferentes tipos de containers de produtos
            produtos = []
            
            # Tenta diferentes seletores
            seletores = [
                'div.andes-card',
                'li.ui-search-layout__item',
                'div.poly-card__content',
                'div.promotion-item',
                'article.poly-card',
                'div[class*="promotion"]',
                'div[class*="deal"]'
            ]
            
            for seletor in seletores:
                elementos = soup.select(seletor)
                if elementos:
                    produtos.extend(elementos[:3])
                    print(f"Encontrados {len(elementos)} produtos com seletor: {seletor}")
            
            for produto in produtos[:5]:
                try:
                    # Extrair texto completo e buscar padrões
                    texto_produto = produto.get_text(separator=' ', strip=True)
                    
                    # Buscar título
                    titulo = None
                    titulo_elem = produto.find(['h2', 'h3', 'p', 'span'], class_=re.compile('title|name', re.I))
                    if titulo_elem:
                        titulo = titulo_elem.get_text(strip=True)
                    elif 'R$' in texto_produto:
                        # Pegar texto antes do preço como título
                        titulo = texto_produto.split('R$')[0].strip()[:100]
                    
                    # Buscar preço
                    preco_match = re.search(r'R\$\s*([\d.,]+)', texto_produto)
                    preco = preco_match.group(0) if preco_match else None
                    
                    # Buscar desconto
                    desconto_match = re.search(r'(\d+)%\s*OFF', texto_produto, re.I)
                    if not desconto_match:
                        desconto_match = re.search(r'(\d+)%', texto_produto)
                    desconto = f"{desconto_match.group(1)}% OFF" if desconto_match else None
                    
                    # Buscar link
                    link_elem = produto.find('a', href=True)
                    link = link_elem['href'] if link_elem else None
                    if link and not link.startswith('http'):
                        link = f"https://www.mercadolivre.com.br{link}"
                    
                    # Adicionar se tiver informações mínimas
                    if titulo and preco and link:
                        ofertas.append({
                            'titulo': titulo[:100],
                            'preco_atual': preco,
                            'desconto': desconto or 'Oferta Especial',
                            'link': link.split('?')[0] if '?' in link else link,
                            'loja': 'Mercado Livre',
                            'categoria': 'Ofertas do Dia'
                        })
                        print(f"Oferta encontrada: {titulo[:50]}...")
                        
                except Exception as e:
                    continue
            
        time.sleep(random.uniform(3, 6))
    
    print(f"Total de ofertas ML encontradas: {len(ofertas)}")
    return ofertas[:10]

async def buscar_ofertas_amazon_melhorado():
    """Busca ofertas na Amazon com estratégia melhorada"""
    print("Iniciando busca na Amazon...")
    ofertas = []
    
    # URLs específicas de categorias com ofertas
    urls_amazon = [
        'https://www.amazon.com.br/deals',
        'https://www.amazon.com.br/gp/goldbox',
        'https://www.amazon.com.br/b?node=17877554011',  # Eletrônicos em oferta
        'https://www.amazon.com.br/b?node=16339926011',  # Computadores e Informática
        'https://www.amazon.com.br/s?bbn=16209062011&rh=n%3A16209062011%2Cp_n_deal_type%3A23565886011',  # Ofertas relâmpago
    ]
    
    for url in urls_amazon:
        print(f"Buscando em: {url}")
        response = fazer_requisicao(url)
        
        if response:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Buscar produtos com diferentes seletores
            produtos = []
            
            seletores = [
                'div[data-testid="deal-card"]',
                'div.s-result-item',
                'div[class*="deal"]',
                'div.octopus-pc-card',
                'div.a-section.octopus-pc-item',
                'div[data-asin]',
                'div.sg-col-inner'
            ]
            
            for seletor in seletores:
                elementos = soup.select(seletor)
                if elementos:
                    produtos.extend(elementos[:3])
                    print(f"Encontrados {len(elementos)} produtos Amazon com: {seletor}")
            
            for produto in produtos[:5]:
                try:
                    texto_produto = produto.get_text(separator=' ', strip=True)
                    
                    # Extrair ASIN se disponível
                    asin = produto.get('data-asin')
                    
                    # Buscar título
                    titulo_elem = produto.find(['h2', 'span'], class_=re.compile('a-size-base|a-size-mini|DealTitle', re.I))
                    titulo = titulo_elem.get_text(strip=True) if titulo_elem else texto_produto[:100]
                    
                    # Buscar preço
                    preco_elem = produto.find('span', class_=re.compile('a-price|price', re.I))
                    if preco_elem:
                        preco = preco_elem.get_text(strip=True)
                    else:
                        preco_match = re.search(r'R\$\s*([\d.,]+)', texto_produto)
                        preco = preco_match.group(0) if preco_match else "Ver preço"
                    
                    # Buscar desconto
                    desconto_elem = produto.find('span', class_=re.compile('savingsPercentage|pct-off|badge', re.I))
                    if desconto_elem:
                        desconto = desconto_elem.get_text(strip=True)
                    else:
                        desconto_match = re.search(r'(\d+)%', texto_produto)
                        desconto = f"{desconto_match.group(1)}% OFF" if desconto_match else "Oferta"
                    
                    # Criar link de afiliado
                    if asin:
                        link = f"https://www.amazon.com.br/dp/{asin}?tag={AMAZON_AFFILIATE_TAG}"
                    else:
                        link_elem = produto.find('a', href=True)
                        if link_elem and '/dp/' in link_elem['href']:
                            asin = link_elem['href'].split('/dp/')[1].split('/')[0]
                            link = f"https://www.amazon.com.br/dp/{asin}?tag={AMAZON_AFFILIATE_TAG}"
                        else:
                            link = f"https://www.amazon.com.br/deals?tag={AMAZON_AFFILIATE_TAG}"
                    
                    if titulo and link:
                        ofertas.append({
                            'titulo': titulo[:100],
                            'preco_atual': preco,
                            'desconto': desconto,
                            'link': link,
                            'loja': 'Amazon',
                            'categoria': 'Ofertas Especiais',
                            'tem_afiliado': True
                        })
                        print(f"Oferta Amazon encontrada: {titulo[:50]}...")
                        
                except Exception as e:
                    continue
            
        time.sleep(random.uniform(3, 6))
    
    print(f"Total de ofertas Amazon encontradas: {len(ofertas)}")
    return ofertas[:10]

async def criar_relatorio_melhorado(ofertas_ml, ofertas_amazon):
    """Cria relatório detalhado com informações de debug"""
    timestamp = datetime.now().strftime("%d/%m/%Y às %H:%M")
    
    relatorio = f"""
📊 **RELATÓRIO DE OFERTAS - SISTEMA V2**
📅 {timestamp}

🔍 **Resumo da Busca:**
- Ofertas Mercado Livre: {len(ofertas_ml)}
- Ofertas Amazon: {len(ofertas_amazon)}
- Total encontrado: {len(ofertas_ml) + len(ofertas_amazon)}

{'='*30}
"""
    
    if ofertas_ml:
        relatorio += "\n🛍️ **MERCADO LIVRE**\n"
        relatorio += "⚠️ *Gere links de afiliado no painel ML*\n\n"
        
        for i, oferta in enumerate(ofertas_ml[:7], 1):
            relatorio += f"""
📌 **{i}. {oferta['titulo']}**
💰 {oferta['preco_atual']}
🏷️ {oferta['desconto']}
🔗 Link: `{oferta['link']}`

"""
    else:
        relatorio += "\n❌ Nenhuma oferta do ML capturada\n"
    
    if ofertas_amazon:
        relatorio += "\n\n📦 **AMAZON** ✅ Links prontos\n\n"
        
        for i, oferta in enumerate(ofertas_amazon[:7], 1):
            relatorio += f"""
📌 **{i}. {oferta['titulo']}**
💰 {oferta['preco_atual']}
🏷️ {oferta['desconto']}
🔗 Link Afiliado: `{oferta['link']}`

"""
    else:
        relatorio += "\n❌ Nenhuma oferta Amazon capturada\n"
    
    if not ofertas_ml and not ofertas_amazon:
        relatorio += """
⚠️ **DIAGNÓSTICO:**
- Sites podem estar bloqueando requisições
- Estrutura HTML pode ter mudado
- Considere usar APIs oficiais ou feeds RSS
- Verifique os logs para mais detalhes
"""
    
    return relatorio

async def enviar_relatorio(relatorio):
    """Envia relatório via Telegram"""
    bot = telegram.Bot(token=TELEGRAM_TOKEN)
    
    try:
        # Dividir mensagens longas
        if len(relatorio) > 4000:
            partes = [relatorio[i:i+3900] for i in range(0, len(relatorio), 3900)]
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
        print("✅ Relatório enviado com sucesso!")
        return True
    except Exception as e:
        print(f"❌ Erro ao enviar: {e}")
        return False

async def main():
    """Função principal com debug melhorado"""
    print("="*50)
    print(f"Iniciando busca - {datetime.now()}")
    print("="*50)
    
    ofertas_ml = await buscar_ofertas_mercado_livre_melhorado()
    ofertas_amazon = await buscar_ofertas_amazon_melhorado()
    
    relatorio = await criar_relatorio_melhorado(ofertas_ml, ofertas_amazon)
    await enviar_relatorio(relatorio)
    
    print("="*50)
    print("Processo finalizado!")
    print("="*50)

if __name__ == "__main__":
    asyncio.run(main())

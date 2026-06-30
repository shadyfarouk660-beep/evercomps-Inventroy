import streamlit as st
import pandas as pd
import re

# 1. CHANGE LOGO & BROWSER TAB NAME HERE (e.g., "💻" or "🏢")
st.set_page_config(page_title="Evercomps Inventory Portal", page_icon="💻", layout="wide")

# 2. CHANGE THE MAIN PAGE TITLE AND EMBEDDED LOGO HERE
st.title("💻 Evercomps Inventory Search Portal")

excel_file = "inventory.xlsx.xlsx"


@st.cache_data(hash_funcs={pd.ExcelFile: id})
def load_all_inventory(file_path):
    try:
        xls = pd.ExcelFile(file_path)
        all_data = {}
        
        for sheet_name in xls.sheet_names:
            if sheet_name.upper() == "HOMEPAGE":
                continue
                
            preview_df = pd.read_excel(xls, sheet_name=sheet_name, nrows=5, header=None, dtype=str)
            target_header_row = 1  
            header_keywords = ['ITEM #', 'ITEM NO', 'PART NO', 'PART NUMBER', 'ITEM NAME', 'PRODUCT NAME', 'AVAILABILITY']
            
            for idx, row in preview_df.iterrows():
                row_vals = [str(val).upper().strip() for val in row.dropna()]
                if any(kw in row_vals for kw in header_keywords):
                    target_header_row = idx
                    break
            
            df = pd.read_excel(xls, sheet_name=sheet_name, header=target_header_row, dtype=str)
            df = df.dropna(how='all')
            df.columns = [str(c).strip() for c in df.columns]
            
            cleaned_rows = []
            current_sub_category = "General Stock"
            
            for _, row in df.iterrows():
                item_id_col = next((c for c in df.columns if 'ITEM #' in c.upper() or 'ITEM NO' in c.upper()), 'Item #')
                part_no_col = next((c for c in df.columns if 'PART' in c.upper()), 'Part No')
                item_name_col = next((c for c in df.columns if 'NAME' in c.upper() or 'DESC' in c.upper()), 'Item Name')
                availability_col = next((c for c in df.columns if 'AVAIL' in c.upper()), 'Availability')
                price_col = next((c for c in df.columns if 'PRICE' in c.upper() or 'SALE' in c.upper()), None)
                
                item_id = str(row.get(item_id_col, '')).strip()
                part_no = str(row.get(part_no_col, '')).strip()
                item_name = str(row.get(item_name_col, '')).strip()
                availability = str(row.get(availability_col, '')).strip()
                price = str(row.get(price_col, '')).strip() if price_col else ''
                
                item_id = '' if item_id.lower() in ['nan', 'none', ''] else item_id
                part_no = '' if part_no.lower() in ['nan', 'none', ''] else part_no
                item_name = '' if item_name.lower() in ['nan', 'none', ''] else item_name
                availability = '' if availability.lower() in ['nan', 'none', ''] else availability
                price = '' if price.lower() in ['nan', 'none', ''] else price
                
                if not availability and not price:
                    banner_text = item_id or part_no or item_name
                    if banner_text and len(banner_text) > 2:
                        current_sub_category = banner_text
                    continue
                
                if item_id or part_no or item_name or availability or price:
                    row_dict = row.to_dict()
                    row_dict['Category Group'] = current_sub_category
                    
                    if price and price_col:
                        numeric_digits = re.sub(r'[^\d]', '', price)
                        if numeric_digits:
                            row_dict[price_col] = f"KSh {int(numeric_digits):,}"
                    
                    cleaned_rows.append(row_dict)
            
            if cleaned_rows:
                processed_df = pd.DataFrame(cleaned_rows)
                cols = ['Category Group'] + [c for c in processed_df.columns if c != 'Category Group']
                all_data[sheet_name] = processed_df[cols]
                
        return all_data
    except Exception as e:
        st.error(f"Error handling columns: {e}")
        return None

inventory_dict = load_all_inventory(excel_file)

if inventory_dict:
    st.sidebar.header("🔍 Filter Options")
    sheet_list = list(inventory_dict.keys())
    selected_sheet = st.sidebar.selectbox("Select Brand / Category Tab", sheet_list)
    
    st.sidebar.subheader("📌 Filter by Stock Status")
    status_filter = st.sidebar.radio("Show:", ["All Items", "Available Stock", "Not Available / Out of Stock"])
    
    search_query = st.sidebar.text_input("Search Item (SKU, Name, Category)")

    df_to_show = inventory_dict[selected_sheet]
    avail_col_name = next((c for c in df_to_show.columns if 'AVAIL' in c.upper()), None)
    
    total_count = len(df_to_show)
    available_count = 0
    out_of_stock_count = 0
    
    if avail_col_name:
        is_avail_mask = df_to_show[avail_col_name].astype(str).str.upper().str.contains('AVAILABLE|YES|IN STOCK|^[1-9]', regex=True)
        available_count = is_avail_mask.sum()
        
        is_out_mask = df_to_show[avail_col_name].astype(str).str.upper().str.contains('NOT AVAILABLE|OUT|NO|^0$', regex=True) | (df_to_show[avail_col_name] == '')
        out_of_stock_count = is_out_mask.sum()
        
        if (available_count + out_of_stock_count) < total_count:
            out_of_stock_count = total_count - available_count

    if status_filter == "Available Stock" and avail_col_name:
        df_to_show = df_to_show[is_avail_mask]
    elif status_filter == "Not Available / Out of Stock" and avail_col_name:
        df_to_show = df_to_show[is_out_mask]

    if search_query:
        mask = df_to_show.astype(str).apply(lambda row: row.str.contains(search_query, case=False).any(), axis=1)
        filtered_df = df_to_show[mask]
    else:
        filtered_df = df_to_show

    # 3. CHANGE THE MAIN SUBHEADER SUBTITLE LOGO TEXT HERE
    st.subheader(f"📋 Current Stock: {selected_sheet}")
    
    col1, col2, col3 = st.columns(3)
    col1.metric("📦 Total Items Registered", total_count)
    col2.metric("✅ Available In Stock", available_count)
    col3.metric("❌ Out of Stock / Missing", out_of_stock_count)
    
    st.divider()
    st.dataframe(filtered_df, width="stretch", hide_index=True)
else:
    st.warning("Could not pull records. Verify your spreadsheet layout columns.")

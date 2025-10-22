from django import forms
import pandas as pd
import io

class EmailForm(forms.Form):
    recipient = forms.EmailField(
        label='Recipient Email',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'recipient@example.com'})
    )
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Email Subject'})
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Your message...'})
    )
    cc = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'CC (optional)'})
    )


class BulkEmailForm(forms.Form):
    excel_file = forms.FileField(
        label='Excel File',
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.xlsx,.xls'})
    )
    default_subject = forms.CharField(
        max_length=200,
        label='Default Subject',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Subject for all emails'})
    )
    use_custom_subject = forms.BooleanField(
        required=False,
        initial=False,
        label='Use custom subject from Excel?',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    def clean_excel_file(self):
        excel_file = self.cleaned_data.get('excel_file')
        if excel_file:
            # Check file extension
            if not excel_file.name.endswith(('.xlsx', '.xls')):
                raise forms.ValidationError('Please upload a valid Excel file (.xlsx or .xls)')
            
            # Try to read the file to validate it's a proper Excel file
            try:
                # Read file content into memory
                file_content = excel_file.read()
                
                # Use pandas to read the Excel file
                df = pd.read_excel(io.BytesIO(file_content))
                
                # Check for required columns
                if 'email' not in df.columns:
                    raise forms.ValidationError('Excel file must contain an "email" column')
                    
                if df['email'].isnull().all() or len(df) == 0:
                    raise forms.ValidationError('The Excel file contains no data or empty email column')
                    
                # Reset file pointer for future use
                excel_file.seek(0)
                    
            except Exception as e:
                raise forms.ValidationError(f'Error reading Excel file: {str(e)}')
                
        return excel_file
    


# forms.py
class BulkEmailForm(forms.Form):
    excel_file = forms.FileField(
        label='Excel File',
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.xlsx,.xls'})
    )
    default_subject = forms.CharField(
        max_length=200,
        label='Default Subject',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Subject for all emails'})
    )
    use_custom_subject = forms.BooleanField(
        required=False,
        initial=False,
        label='Use custom subject from Excel?',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    def clean_excel_file(self):
        excel_file = self.cleaned_data.get('excel_file')
        if excel_file:
            # Check file extension
            if not excel_file.name.endswith(('.xlsx', '.xls')):
                raise forms.ValidationError('Please upload a valid Excel file (.xlsx or .xls)')
            
            # Try to read the file to validate it's a proper Excel file
            try:
                # Read file content into memory
                file_content = excel_file.read()
                
                # Use pandas to read the Excel file
                df = pd.read_excel(io.BytesIO(file_content))
                
                # Check for required columns
                missing_columns = []
                if 'email' not in df.columns:
                    missing_columns.append('email')
                if 'message' not in df.columns:
                    missing_columns.append('message')
                
                if missing_columns:
                    raise forms.ValidationError(
                        f'Excel file is missing required columns: {", ".join(missing_columns)}. '
                        f'Please make sure your Excel file has columns named exactly: "email" and "message".'
                    )
                    
                # Check if email column has data
                if df['email'].isnull().all() or len(df) == 0:
                    raise forms.ValidationError('The Excel file contains no data or empty email column')
                
                # Check email format
                invalid_emails = []
                for i, email in enumerate(df['email']):
                    if pd.notna(email) and isinstance(email, str) and '@' in email:
                        continue  # Valid email
                    invalid_emails.append((i+2, email))  # +2 for header row and 0-indexing
                
                if invalid_emails:
                    error_examples = ', '.join([f'row {row}: "{email}"' for row, email in invalid_emails[:3]])
                    if len(invalid_emails) > 3:
                        error_examples += f', ... and {len(invalid_emails) - 3} more'
                    raise forms.ValidationError(
                        f'Found {len(invalid_emails)} invalid email entries. Examples: {error_examples}'
                    )
                    
                # Reset file pointer for future use
                excel_file.seek(0)
                    
            except Exception as e:
                if 'email' in str(e).lower():
                    raise forms.ValidationError('Error reading Excel file. Please check the format of your email column.')
                else:
                    raise forms.ValidationError(f'Error reading Excel file: {str(e)}')
                
        return excel_file
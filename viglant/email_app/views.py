from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import EmailMessage
from django.contrib import messages
from django.http import HttpResponse, JsonResponse  
from django.views.decorators.csrf import csrf_exempt
import pandas as pd
import os
import io  
from .forms import EmailForm, BulkEmailForm
from .models import EmailLog, BulkEmailJob

def send_email_view(request):
    if request.method == 'POST':
        form = EmailForm(request.POST)
        if form.is_valid():
            try:
                email = EmailMessage(
                    subject=form.cleaned_data['subject'],
                    body=form.cleaned_data['message'],
                    from_email='watsonluchisoyi@gmail.com',
                    to=[form.cleaned_data['recipient']],
                    cc=[form.cleaned_data['cc']] if form.cleaned_data['cc'] else [],
                )
                
                email.send()
                
                EmailLog.objects.create(
                    recipient=form.cleaned_data['recipient'],
                    subject=form.cleaned_data['subject'],
                    message=form.cleaned_data['message'],
                    status='sent'
                )                
                messages.success(request, 'Email sent successfully!')
                return redirect('send_email')
                
            except Exception as e:
                EmailLog.objects.create(
                    recipient=form.cleaned_data['recipient'],
                    subject=form.cleaned_data['subject'],
                    message=form.cleaned_data['message'],
                    status='failed',
                    error_message=str(e)
                )
                messages.error(request, f'Failed to send email: {str(e)}')
    else:
        form = EmailForm()
    
    return render(request, 'email_app/send_email.html', {
        'form': form,
        'email_backend': 'django.core.mail.backends.console.EmailBackend'
    })


def email_logs_view(request):
    logs = EmailLog.objects.all().order_by('-sent_at')
    bulk_jobs = BulkEmailJob.objects.all().order_by('-created_at')
    
    # Calculate statistics
    successful_emails = EmailLog.objects.filter(status='sent').count()
    failed_emails = EmailLog.objects.filter(status='failed').count()
    
    return render(request, 'email_app/email_logs.html', {
        'logs': logs,
        'bulk_jobs': bulk_jobs,
        'successful_emails': successful_emails,
        'failed_emails': failed_emails,
    })


# Add this to your views.py if you want to show progress
def bulk_email_progress_view(request, job_id):
    job = get_object_or_404(BulkEmailJob, id=job_id)
    return JsonResponse({
        'total': job.total_emails,
        'processed': job.successful_emails + job.failed_emails,
        'successful': job.successful_emails,
        'failed': job.failed_emails,
        'status': job.status
    })


# email_app/views.py
def bulk_email_view(request):
    if request.method == 'POST':
        print("=== FORM SUBMISSION RECEIVED ===")
        print(f"POST data: {dict(request.POST)}")
        print(f"FILES data: {dict(request.FILES)}")
        
        # Manual form validation instead of using Django forms
        if 'excel_file' not in request.FILES:
            messages.error(request, 'Please select an Excel file.')
            return redirect('bulk_email')
            
        if 'default_subject' not in request.POST or not request.POST['default_subject'].strip():
            messages.error(request, 'Please enter a subject.')
            return redirect('bulk_email')
            
        excel_file = request.FILES['excel_file']
        default_subject = request.POST['default_subject']
        use_custom_subject = request.POST.get('use_custom_subject', False)
        
        try:
            # Read the Excel file
            df = pd.read_excel(excel_file)
            print(f"Excel columns: {list(df.columns)}")
            print(f"Excel rows: {len(df)}")
            
            # Validate columns
            if 'email' not in df.columns:
                messages.error(request, 'Excel file must contain an "email" column')
                return redirect('bulk_email')
                
            if 'message' not in df.columns:
                messages.error(request, 'Excel file must contain a "message" column')
                return redirect('bulk_email')
            
            # Create bulk job record
            bulk_job = BulkEmailJob.objects.create(
                subject=default_subject,
                total_emails=len(df),
                status='processing'
            )
            
            # Process emails
            successful = 0
            failed = 0
            
            for index, row in df.iterrows():
                try:
                    email = str(row['email']).strip()
                    
                    # Skip empty or invalid emails
                    if not email or pd.isna(email) or '@' not in email:
                        failed += 1
                        continue
                        
                    message = str(row.get('message', '')).strip()
                    if not message:
                        message = "No message content provided."
                        
                    # Determine subject
                    subject = default_subject
                    if use_custom_subject and 'subject' in df.columns and pd.notna(row.get('subject')):
                        subject = str(row.get('subject', default_subject)).strip()
                    
                    # Personalize message if name column exists
                    if 'name' in df.columns and pd.notna(row.get('name')):
                        name = str(row.get('name', '')).strip()
                        message = message.replace('{name}', name)
                    
                    print(f"Preparing to send to: {email}, Subject: {subject}")
                    
                    # Send email (using console backend for testing)
                    email_msg = EmailMessage(
                        subject=subject,
                        body=message,
                        from_email='noreply@example.com',
                        to=[email],
                    )
                    email_msg.send()
                    
                    # Log successful email
                    EmailLog.objects.create(
                        recipient=email,
                        subject=subject,
                        message=message,
                        status='sent'
                    )
                    successful += 1
                    
                except Exception as e:
                    print(f"Error processing row {index}: {str(e)}")
                    failed += 1
            
            # Update bulk job status
            bulk_job.successful_emails = successful
            bulk_job.failed_emails = failed
            bulk_job.status = 'completed'
            bulk_job.save()
            
            messages.success(request, f'Bulk email job completed! Successful: {successful}, Failed: {failed}')
            return redirect('bulk_email')
            
        except Exception as e:
            print(f"Error processing Excel file: {str(e)}")
            messages.error(request, f'Error processing Excel file: {str(e)}')
    
    # If GET request or form processing failed
    return render(request, 'email_app/bulk_email.html', {'form': BulkEmailForm()})


# email_app/views.py
def bulk_email_debug_view(request):
    debug_info = ""
    if request.method == 'POST':
        debug_info += "=== FORM SUBMISSION DETECTED ===\n\n"
        
        # Check if form data is being received
        debug_info += f"POST data: {dict(request.POST)}\n\n"
        debug_info += f"FILES data: {dict(request.FILES)}\n\n"
        
        # Test the form validation
        form = BulkEmailForm(request.POST, request.FILES)
        debug_info += f"Form is valid: {form.is_valid()}\n\n"
        
        if not form.is_valid():
            debug_info += f"Form errors: {form.errors}\n\n"
        else:
            debug_info += "Form is valid! Processing should continue.\n\n"
            
            # Try to read the Excel file
            try:
                excel_file = request.FILES['excel_file']
                debug_info += f"File name: {excel_file.name}\n"
                debug_info += f"File size: {excel_file.size} bytes\n"
                
                # Try to read the file
                df = pd.read_excel(excel_file)
                debug_info += f"Columns found: {list(df.columns)}\n"
                debug_info += f"Number of rows: {len(df)}\n\n"
                
                # Check for required columns
                if 'email' not in df.columns:
                    debug_info += "ERROR: Missing 'email' column!\n"
                if 'message' not in df.columns:
                    debug_info += "ERROR: Missing 'message' column!\n"
                
                if 'email' in df.columns:
                    debug_info += f"Email sample: {df['email'].head().tolist()}\n"
                
            except Exception as e:
                debug_info += f"ERROR reading Excel: {str(e)}\n"
    
    return render(request, 'email_app/debug.html', {'debug_info': debug_info})    




# Add this to your views.py
def download_excel_template(request):
    import pandas as pd
    from io import BytesIO
    
    # Create sample data
    data = {
        'email': ['recipient1@example.com', 'recipient2@example.com', 'recipient3@example.com'],
        'message': [
            'Hello {name}, welcome to our service!',
            'Hi {name}, thank you for joining our newsletter!',
            'This is a general notification message'
        ],
        'name': ['John Doe', 'Jane Smith', ''],
        'subject': ['Welcome Email', '', 'General Notification']
    }
    
    df = pd.DataFrame(data)
    
    # Create Excel file in memory
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Email Data', index=False)
    
    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="email_template.xlsx"'
    
    return response
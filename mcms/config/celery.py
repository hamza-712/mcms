"""
Celery configuration for MCMS project.
Handles async task execution via Redis broker.
"""

import os
from celery import Celery
from celery.schedules import crontab

# Set default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mcms.config.settings.development')

app = Celery('mcms')

# Load configuration from Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all registered Django apps
app.autodiscover_tasks()

# Celery configuration
app.conf.update(
    # Broker settings
    broker_url=os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    result_backend=os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/1'),
    
    # Serialization
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Europe/London',
    enable_utc=True,
    
    # Task settings
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=28 * 60,  # 28 minutes (soft timeout before hard limit)
    task_acks_late=True,  # Acknowledge task only after successful execution
    worker_prefetch_multiplier=4,  # Number of tasks to prefetch
    
    # Result settings
    result_expires=3600,  # 1 hour
    result_backend_transport_options={
        'master_name': 'mymaster',
        'retry_on_timeout': True,
    },
    
    # Worker settings
    worker_disable_rate_limits=False,
    worker_max_tasks_per_child=1000,
    
    # Beat settings (for periodic tasks)
    beat_scheduler='django_celery_beat.schedulers:DatabaseScheduler',
    beat_schedule={
        # Order status checks
        'check-order-status-hourly': {
            'task': 'mcms.apps.orders.tasks.check_order_status',
            'schedule': 3600.0,  # Every hour
        },
        # Send pending notifications
        'send-pending-notifications': {
            'task': 'mcms.apps.notifications.tasks.send_pending_notifications',
            'schedule': 300.0,  # Every 5 minutes
        },
        # Generate daily reports
        'generate-daily-reports': {
            'task': 'mcms.apps.reports.tasks.generate_daily_report',
            'schedule': crontab(hour=0, minute=0),  # Every day at midnight
        },
        # Check MOT and insurance expiry
        'check-vehicle-alerts': {
            'task': 'mcms.apps.fleet.tasks.check_vehicle_alerts',
            'schedule': crontab(hour='*/6'),  # Every 6 hours
        },
        # Archive old logs
        'archive-old-logs': {
            'task': 'mcms.apps.core.tasks.archive_old_logs',
            'schedule': crontab(hour=3, minute=0),  # Daily at 3 AM
        },
    },
)


@app.task(bind=True)
def debug_task(self):
    """Debug task for testing Celery setup."""
    print(f'Request: {self.request!r}')


# Error handling for broker connection
@app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """Setup periodic tasks."""
    sender.add_periodic_task(
        60.0,
        debug_task.s(),
        name='debug task every minute'
    )


# Signal handlers for task lifecycle
@app.task(bind=True)
def on_task_retry(self, exc, task_id, args, kwargs, einfo):
    """Handle task retry."""
    print(f'Task {task_id} is being retried due to: {exc}')


@app.task(bind=True)
def on_task_failure(self, exc, task_id, args, kwargs, einfo, **kw):
    """Handle task failure."""
    print(f'Task {task_id} failed with error: {exc}')

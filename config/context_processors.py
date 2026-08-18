from accounts.models import CompanyProfile


def company_context(request):
    return {
        'company': CompanyProfile.get_active(),
    }

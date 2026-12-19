class TableSessionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # اگر در آدرس پارامتر میز وجود داشت (مثلاً ?table=5)
        table = request.GET.get('table')
        if table:
            request.session['table_number'] = str(table).strip()
        
        response = self.get_response(request)
        return response

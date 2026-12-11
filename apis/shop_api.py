import requests

from core.http_client import HttpClient


class ShopAPI:
    """
    业务接口对象层（API Object Model）：
    把散落在各个用例里的 `/rest/...`、`/api/...` 路径统一收口到一个类里。
    以后后端如果把路径从 `/api/BasketItems/` 改成 `/v2/basket/items`，全项目只需改这一处！
    """

    PRODUCTS_SEARCH = "/rest/products/search"
    BASKET_ITEMS = "/api/BasketItems/"
    BASKET_DETAIL = "/rest/basket/{bid}"

    def __init__(self, client: HttpClient):
        self.client = client

    def search_products(self, keyword: str) -> requests.Response:
        """按关键词搜索商品"""
        return self.client.get(self.PRODUCTS_SEARCH, params={"q": keyword})

    def add_to_basket(self, product_id: int, basket_id: int, quantity: int = 1) -> requests.Response:
        """商品加入购物车"""
        return self.client.post(
            self.BASKET_ITEMS,
            json={"ProductId": product_id, "BasketId": basket_id, "quantity": quantity},
        )

    def update_item_quantity(self, item_id: int, quantity: int) -> requests.Response:
        """修改指定购物车明细的数量"""
        # TODO 1: 调用 self.client.put(f"{self.BASKET_ITEMS}{item_id}", json={"quantity": quantity}) 并 return
        return self.client.put(f"{self.BASKET_ITEMS}{item_id}",json={"quantity": quantity})

    def delete_item(self, item_id: int) -> requests.Response:
        """删除指定购物车明细"""
        # TODO 2: 调用 self.client.delete(f"{self.BASKET_ITEMS}{item_id}") 并 return
        return self.client.delete(f"{self.BASKET_ITEMS}{item_id}")

    def get_basket(self, basket_id: int) -> requests.Response:
        """查询指定购物车详情"""
        return self.client.get(self.BASKET_DETAIL.format(bid=basket_id))

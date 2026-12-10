import allure
import pytest

pytestmark = pytest.mark.shop


@allure.feature("C端电商购物主链路")
@pytest.mark.smoke
def test_shop_cart_full_lifecycle(shopper: dict):
    """
    完整电商购物闭环（参数上下游关联）：
    1. 搜索苹果汁拿到 product_id
    2. 加入购物车（数量 1）拿到 basket_item_id
    3. 修改购物车该商品数量为 3
    4. 查询购物车确认商品存在且数量为 3
    5. 从购物车删除该商品并确认购物车已清空
    """
    client = shopper["client"]
    bid = shopper["bid"]

    # TODO 1: 搜索苹果汁：search_resp = client.get("/rest/products/search", params={"q": "apple"})
    #         断言 search_resp.status_code == 200
    #         提取第 1 个商品 ID：product_id = search_resp.json()["data"][0]["id"]

    # TODO 2: 加入购物车：add_resp = client.post("/api/BasketItems/", json={"ProductId": product_id, "BasketId": bid, "quantity": 1})
    #         断言 add_resp.status_code == 200
    #         提取购物车明细 ID：item_id = add_resp.json()["data"]["id"]

    # TODO 3: 修改数量为 3：put_resp = client.put(f"/api/BasketItems/{item_id}", json={"quantity": 3})
    #         断言 put_resp.status_code == 200 且 put_resp.json()["data"]["quantity"] == 3

    # TODO 4: 查询购物车：basket_resp = client.get(f"/rest/basket/{bid}")
    #         断言 basket_resp.status_code == 200
    #         products = basket_resp.json()["data"]["Products"]
    #         断言 len(products) == 1 且 products[0]["BasketItem"]["quantity"] == 3

    # TODO 5: 删除购物车商品：del_resp = client.delete(f"/api/BasketItems/{item_id}")
    #         断言 del_resp.status_code == 200
    #         再次 client.get(f"/rest/basket/{bid}") 断言 len(resp.json()["data"]["Products"]) == 0
    search_resp = client.get("/rest/products/search",params={"q": "apple"})
    assert search_resp.status_code == 200
    product_id = search_resp.json()["data"][0]["id"]

    add_resp = client.post("/api/BasketItems/",json={"ProductId": product_id, "BasketId": bid, "quantity": 1})
    assert add_resp.status_code == 200
    item_id = add_resp.json()["data"]["id"]

    put_resp = client.put(f"/api/BasketItems/{item_id}", json={"quantity": 3})
    assert put_resp.status_code == 200 and put_resp.json()["data"]["quantity"] == 3

    basket_resp = client.get(f"/rest/basket/{bid}")
    assert basket_resp.status_code == 200
    products = basket_resp.json()["data"]["Products"]
    assert len(products) == 1 and products[0]["BasketItem"]["quantity"] == 3

    del_resp = client.delete(f"/api/BasketItems/{item_id}")
    assert del_resp.status_code == 200

    empty_resp = client.get(f"/rest/basket/{bid}")
    assert len(empty_resp.json()["data"]["Products"]) == 0
